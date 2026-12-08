"""req_005 — Mode 2 multi-file upload: batches (TC-005-01 … 03, 05 … 16)."""

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from api.tests.files import docx_file, oversized_file, txt_file
from chapters.models import BatchStatus, Chapter, ChapterStatus, UploadBatch
from chapters.tests.factories import create_chapter
from novels.models import Novel
from novels.tests.factories import create_novel


class BatchTestCase(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        self.client = APIClient()
        self.client.force_login(self.owner)

    def upload(self, files, client=None):
        return (client or self.client).post(f"/api/v1/novels/{self.novel.id}/batches/", {"files": files},
                                            format="multipart")

    def make_batch(self, *names):
        """A batch with one .txt file per name, uploaded in the given order."""
        response = self.upload([txt_file(f"{name}.txt", f"Text of {name}") for name in names])
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def titles(self, batch):
        return [chapter["title"] for chapter in batch["chapters"]]

    def reorder(self, batch, **body):
        return self.client.patch(f"/api/v1/batches/{batch['id']}/", body, format="json")


class UploadTests(BatchTestCase):
    def test_tc_005_01_upload_txt_and_docx_creates_preview_batch(self):
        """TC-005-01: 201 PREVIEW batch with one DRAFT chapter per file; title = file name without extension."""
        response = self.upload([
            txt_file("Chapter 1.txt", "First line\n\nSecond line"),
            docx_file("Chapter 2.docx", ["Para A", "Para B"]),
            txt_file("ตอนที่ 3.TXT", "สวัสดี"),
        ])

        self.assertEqual(response.status_code, 201)
        batch = response.json()
        self.assertEqual(batch["status"], "PREVIEW")
        self.assertEqual(batch["sort_mode"], "UPLOAD_ORDER")
        self.assertEqual(batch["novel_id"], self.novel.id)
        self.assertEqual(self.titles(batch), ["Chapter 1", "Chapter 2", "ตอนที่ 3"])
        self.assertEqual(batch["chapters"][0]["content_html"], "<p>First line</p><p>Second line</p>")
        self.assertEqual(batch["chapters"][1]["content_html"], "<p>Para A</p><p>Para B</p>")
        self.assertEqual(batch["chapters"][1]["file_name"], "Chapter 2.docx")
        self.assertEqual(set(Chapter.objects.values_list("status", flat=True)), {ChapterStatus.DRAFT})

    def test_tc_005_02_pdf_rejected_and_nothing_created(self):
        """TC-005-02: 415 UNSUPPORTED_FILE_TYPE, details.files lists the file; nothing created."""
        response = self.upload([txt_file("ok.txt", "x"), oversized_file("book.pdf", 10, "application/pdf")])

        self.assertEqual(response.status_code, 415)
        self.assertEqual(response.json()["error"]["code"], "UNSUPPORTED_FILE_TYPE")
        self.assertEqual(response.json()["error"]["details"]["files"], ["book.pdf"])
        self.assertEqual((UploadBatch.objects.count(), Chapter.objects.count()), (0, 0))

    def test_tc_005_03_legacy_doc_rejected(self):
        """TC-005-03: .doc → 415."""
        response = self.upload([oversized_file("old.doc", 10, "application/msword")])

        self.assertEqual(response.status_code, 415)

    def test_tc_005_05_new_batch_is_in_upload_order_after_existing_chapters(self):
        """TC-005-05: chapters in upload order, positions after the novel's last chapter."""
        create_chapter(self.novel, 1)

        batch = self.make_batch("Ch 10", "Ch 2", "Ch 1")

        self.assertEqual(self.titles(batch), ["Ch 10", "Ch 2", "Ch 1"])
        self.assertEqual([c["position"] for c in batch["chapters"]], [2, 3, 4])

    def test_tc_005_14_file_over_2_mb_rejected(self):
        """TC-005-14: a file > 2 MB → 413 FILE_TOO_LARGE with details.files."""
        response = self.upload([oversized_file("long.txt", 2 * 1024 * 1024 + 1, "text/plain")])

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["error"]["details"]["files"], ["long.txt"])
        self.assertEqual(Chapter.objects.count(), 0)

    def test_tc_005_14_too_many_or_no_files_rejected(self):
        """TC-005-14: more than 50 files / no files → 400 VALIDATION_ERROR."""
        too_many = self.upload([txt_file(f"{i}.txt", "x") for i in range(51)])
        none = self.client.post(f"/api/v1/novels/{self.novel.id}/batches/", {}, format="multipart")

        for response in (too_many, none):
            self.assertEqual(response.status_code, 400)
            self.assertIn("files", response.json()["error"]["details"])
        self.assertEqual(Chapter.objects.count(), 0)

    def test_tc_005_15_non_utf8_txt_or_broken_docx_rejected(self):
        """TC-005-15: 415 UNSUPPORTED_FILE_TYPE listing the unreadable files; nothing created."""
        response = self.upload([
            txt_file("thai.txt", "ภาษาไทย", encoding="cp874"),
            oversized_file("broken.docx", 100, "application/octet-stream"),
            txt_file("fine.txt", "ok"),
        ])

        self.assertEqual(response.status_code, 415)
        self.assertEqual(response.json()["error"]["details"]["files"], ["thai.txt", "broken.docx"])
        self.assertEqual(Chapter.objects.count(), 0)

    def test_empty_file_rejected(self):
        response = self.upload([txt_file("blank.txt", "\n  \n")])

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")


class OrderTests(BatchTestCase):
    def test_tc_005_06_alphabetical_uses_natural_sort(self):
        """TC-005-06: Ch 10, Ch 2, Ch 1 → Ch 1, Ch 2, Ch 10."""
        batch = self.make_batch("Ch 10", "Ch 2", "Ch 1")

        response = self.reorder(batch, sort_mode="ALPHABETICAL")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titles(response.json()), ["Ch 1", "Ch 2", "Ch 10"])
        self.assertEqual([c["position"] for c in response.json()["chapters"]], [1, 2, 3])
        self.assertEqual(response.json()["sort_mode"], "ALPHABETICAL")

    def test_tc_005_07_manual_order(self):
        """TC-005-07: MANUAL with valid ids → that order."""
        batch = self.make_batch("A", "B", "C")
        a, b, c = (chapter["id"] for chapter in batch["chapters"])

        response = self.reorder(batch, sort_mode="MANUAL", chapter_ids=[c, a, b])

        self.assertEqual(self.titles(response.json()), ["C", "A", "B"])

    def test_tc_005_07_manual_order_with_foreign_or_missing_ids_returns_400(self):
        """TC-005-07: ids not in the batch / not every id → 400; order unchanged."""
        batch = self.make_batch("A", "B")
        a, b = (chapter["id"] for chapter in batch["chapters"])
        other = create_chapter(self.novel, 99).id

        for ids in ([a, other], [a], [a, a], None):
            with self.subTest(ids=ids):
                body = {"sort_mode": "MANUAL"} | ({"chapter_ids": ids} if ids is not None else {})
                response = self.reorder(batch, **body)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(self.titles(self.client.get(f"/api/v1/batches/{batch['id']}/").json()), ["A", "B"])

    def test_tc_005_08_upload_order_restores_original_order(self):
        """TC-005-08: UPLOAD_ORDER after reordering → original order."""
        batch = self.make_batch("Ch 10", "Ch 2", "Ch 1")
        self.reorder(batch, sort_mode="ALPHABETICAL")

        response = self.reorder(batch, sort_mode="UPLOAD_ORDER")

        self.assertEqual(self.titles(response.json()), ["Ch 10", "Ch 2", "Ch 1"])


class ConfirmTests(BatchTestCase):
    def test_tc_005_09_preview_edits_are_published(self):
        """TC-005-09: edited title / content in the preview = what gets published."""
        batch = self.make_batch("Draft name")
        chapter_id = batch["chapters"][0]["id"]

        edit = self.client.patch(f"/api/v1/batches/{batch['id']}/chapters/{chapter_id}/",
                                 {"title": "Chapter 1 — Rain", "content_html": "<p>New</p><script>x</script>",
                                  "reviewed": True}, format="json")
        self.client.post(f"/api/v1/batches/{batch['id']}/confirm/", {}, format="json")

        self.assertEqual(edit.status_code, 200)
        self.assertEqual(edit.json()["reviewed"], True)
        chapter = APIClient().get(f"/api/v1/chapters/{chapter_id}/").json()
        self.assertEqual((chapter["title"], chapter["content_html"]), ("Chapter 1 — Rain", "<p>New</p>"))

    def test_tc_005_10_skip_publishes_all_in_shown_order(self):
        """TC-005-10: confirm with nothing reviewed (Skip) publishes every chapter in the shown order."""
        batch = self.make_batch("Ch 3", "Ch 1", "Ch 2")
        self.reorder(batch, sort_mode="ALPHABETICAL")

        response = self.client.post(f"/api/v1/batches/{batch['id']}/confirm/", {"schedule": {"mode": "NOW"}},
                                    format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "CONFIRMED")
        self.assertEqual(response.json()["schedule_mode"], "NOW")
        public = APIClient().get(f"/api/v1/novels/{self.novel.id}/chapters/").json()
        self.assertEqual([c["title"] for c in public], ["Ch 1", "Ch 2", "Ch 3"])
        self.assertEqual({c["status"] for c in public}, {"PUBLISHED"})
        self.assertIsNotNone(Novel.objects.get(pk=self.novel.pk).last_published_at)

    def test_confirm_with_scheduled_mode_is_not_available_yet(self):
        batch = self.make_batch("A")

        response = self.client.post(f"/api/v1/batches/{batch['id']}/confirm/",
                                    {"schedule": {"mode": "SAME_TIME"}}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("schedule", response.json()["error"]["details"])

    def test_tc_005_11_guest_cannot_open_chapter_of_batch_in_preview(self):
        """TC-005-11: 404 while the batch is in PREVIEW."""
        batch = self.make_batch("A")

        response = APIClient().get(f"/api/v1/chapters/{batch['chapters'][0]['id']}/")

        self.assertEqual(response.status_code, 404)

    def test_tc_005_12_delete_batch_in_preview_removes_drafts(self):
        """TC-005-12: DELETE in PREVIEW → 204 and drafts removed."""
        batch = self.make_batch("A", "B")

        response = self.client.delete(f"/api/v1/batches/{batch['id']}/")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(Chapter.objects.count(), 0)
        self.assertEqual(UploadBatch.objects.get(pk=batch["id"]).status, BatchStatus.CANCELLED)

    def test_tc_005_12_delete_confirmed_batch_returns_400(self):
        """TC-005-12: DELETE after CONFIRMED → 400; chapters stay published."""
        batch = self.make_batch("A")
        self.client.post(f"/api/v1/batches/{batch['id']}/confirm/", {}, format="json")

        response = self.client.delete(f"/api/v1/batches/{batch['id']}/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Chapter.objects.get().status, ChapterStatus.PUBLISHED)

    def test_tc_005_13_other_writer_cannot_read_or_edit_batch(self):
        """TC-005-13: another writer → 403 NOT_OWNER (read and edit)."""
        batch = self.make_batch("A")
        other = APIClient()
        other.force_login(create_writer())

        responses = [
            other.get(f"/api/v1/batches/{batch['id']}/"),
            other.patch(f"/api/v1/batches/{batch['id']}/", {"sort_mode": "ALPHABETICAL"}, format="json"),
            other.patch(f"/api/v1/batches/{batch['id']}/chapters/{batch['chapters'][0]['id']}/",
                        {"title": "hacked"}, format="json"),
            other.post(f"/api/v1/batches/{batch['id']}/confirm/", {}, format="json"),
            self.upload([txt_file("x.txt", "x")], client=other),
        ]

        for response in responses:
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.assertEqual(Chapter.objects.get().title, "A")

    def test_tc_005_16_batch_not_in_preview_cannot_change(self):
        """TC-005-16: PATCH / chapter edit / confirm after CONFIRMED → 400 VALIDATION_ERROR."""
        batch = self.make_batch("A")
        chapter_id = batch["chapters"][0]["id"]
        self.client.post(f"/api/v1/batches/{batch['id']}/confirm/", {}, format="json")

        responses = [
            self.reorder(batch, sort_mode="ALPHABETICAL"),
            self.client.patch(f"/api/v1/batches/{batch['id']}/chapters/{chapter_id}/", {"title": "x"},
                              format="json"),
            self.client.post(f"/api/v1/batches/{batch['id']}/confirm/", {}, format="json"),
        ]

        for response in responses:
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
