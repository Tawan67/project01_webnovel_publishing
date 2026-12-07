from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from novels.models import ModerationState, Novel, NovelType
from novels.tests.factories import create_novel, create_tag


def detail_url(novel):
    return f"/api/v1/novels/{novel.id}/"


class EditNovelTests(TestCase):
    def setUp(self):
        self.owner = create_writer(display_name="Tawan")
        self.novel = create_novel(self.owner, title="Old title", status="ONGOING")
        self.client = APIClient()
        self.client.force_login(self.owner)

    def test_tc_009_01_owner_updates_novel(self):
        """TC-009-01: owner PATCH /novels/{id}/ → 200, fields updated."""
        response = self.client.patch(
            detail_url(self.novel), {"title": "New title", "status": "COMPLETED", "synopsis": "New synopsis"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.novel.refresh_from_db()
        self.assertEqual(self.novel.title, "New title")
        self.assertEqual(self.novel.status, "COMPLETED")
        self.assertEqual(self.novel.synopsis, "New synopsis")
        self.assertEqual(response.json()["title"], "New title")

    def test_tc_009_02_related_links_list_is_replaced(self):
        """TC-009-02: PATCH with related_links replaces the whole list."""
        self.novel.related_links.create(label="Old A", url="https://example.com/a")
        self.novel.related_links.create(label="Old B", url="https://example.com/b")

        response = self.client.patch(
            detail_url(self.novel), {"related_links": [{"label": "New", "url": "https://example.com/new"}]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(self.novel.related_links.values_list("label", flat=True)), ["New"])
        self.assertEqual([link["label"] for link in response.json()["related_links"]], ["New"])

    def test_patch_without_related_links_keeps_them(self):
        self.novel.related_links.create(label="Keep", url="https://example.com/k")

        self.client.patch(detail_url(self.novel), {"title": "Other"}, format="json")

        self.assertEqual(self.novel.related_links.count(), 1)

    def test_switching_to_translated_defaults_translator(self):
        response = self.client.patch(detail_url(self.novel), {"type": "TRANSLATED"}, format="json")

        self.assertEqual(response.json()["translator"], "Tawan")

    def test_switching_to_original_clears_translated_fields(self):
        novel = create_novel(self.owner, type=NovelType.TRANSLATED, original_title="X", original_language="Japanese",
                             translator="T")

        response = self.client.patch(detail_url(novel), {"type": "ORIGINAL"}, format="json")

        self.assertEqual(response.status_code, 200)
        novel.refresh_from_db()
        self.assertIsNone(novel.original_title)
        self.assertIsNone(novel.original_language)
        self.assertIsNone(novel.translator)

    def test_patch_cannot_change_tags(self):
        """Tags change only through PUT /novels/{id}/tags/ (req_020)."""
        tag = create_tag("romance")

        response = self.client.patch(detail_url(self.novel), {"tag_ids": [tag.id]}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("tag_ids", response.json()["error"]["details"])
        self.assertEqual(self.novel.tags.count(), 0)

    def test_patch_cannot_change_owner(self):
        other = create_writer()

        self.client.patch(detail_url(self.novel), {"writer": other.id}, format="json")

        self.novel.refresh_from_db()
        self.assertEqual(self.novel.writer, self.owner)


class NovelPermissionTests(TestCase):
    def setUp(self):
        self.novel = create_novel(create_writer())

    def test_tc_009_03_non_owner_cannot_edit_or_delete(self):
        """TC-009-03: non-owner PATCH / DELETE novel → 403 NOT_OWNER."""
        client = APIClient()
        client.force_login(create_writer())

        for method, body in [("patch", {"title": "Hacked"}), ("delete", None)]:
            with self.subTest(method=method):
                response = getattr(client, method)(detail_url(self.novel), body, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.novel.refresh_from_db()
        self.assertNotEqual(self.novel.title, "Hacked")
        self.assertEqual(self.novel.state, ModerationState.ACTIVE)

    def test_guest_cannot_edit_or_delete(self):
        for method in ["patch", "delete"]:
            with self.subTest(method=method):
                response = getattr(APIClient(), method)(detail_url(self.novel), {}, format="json")

                self.assertEqual(response.status_code, 401)


class DeleteNovelTests(TestCase):
    def test_tc_009_04_owner_soft_deletes_novel(self):
        """TC-009-04: owner DELETE → 204; novel → 404 for others; DB row kept with state = DELETED.
        (Chapter detail 404 is covered with the chapter endpoints in slice 4.)"""
        owner = create_writer()
        novel = create_novel(owner)
        client = APIClient()
        client.force_login(owner)

        response = client.delete(detail_url(novel))

        self.assertEqual(response.status_code, 204)
        self.assertEqual(APIClient().get(detail_url(novel)).status_code, 404)
        self.assertEqual(APIClient().get(f"/api/v1/novels/{novel.id}/chapters/").status_code, 404)
        self.assertEqual(Novel.objects.get(pk=novel.pk).state, ModerationState.DELETED)

    def test_deleted_novel_cannot_be_edited_again(self):
        owner = create_writer()
        novel = create_novel(owner, state=ModerationState.DELETED)
        client = APIClient()
        client.force_login(owner)

        self.assertEqual(client.patch(detail_url(novel), {"title": "Back"}, format="json").status_code, 404)
