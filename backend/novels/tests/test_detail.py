from datetime import UTC, datetime

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from novels.models import PLACEHOLDER_COVER_URL, ModerationState, NovelType
from novels.tests.factories import create_novel, create_tag, novel_payload


class NovelDetailTests(TestCase):
    def setUp(self):
        self.writer = create_writer(display_name="Tawan")
        self.novel = create_novel(self.writer, title="Dark Magic Academy", illustrator="Kei", synopsis="A boy...")

    def test_tc_007_01_detail_contains_novel_info_fields(self):
        """TC-007-01: GET /novels/{id}/ has cover_url, title, tags, type, related_links, illustrator,
        author_name, status, synopsis, chapter_count."""
        self.novel.tags.add(create_tag("romance"))
        self.novel.related_links.create(label="Original", url="https://example.com/n1")
        create_chapter(self.novel, 1)
        create_chapter(self.novel, 2)
        create_chapter(self.novel, 3, status=ChapterStatus.DRAFT)

        response = APIClient().get(f"/api/v1/novels/{self.novel.id}/")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        for field in ["cover_url", "title", "tags", "type", "related_links", "illustrator",
                      "author_name", "status", "synopsis", "chapter_count"]:
            self.assertIn(field, body)
        self.assertEqual(body["cover_url"], PLACEHOLDER_COVER_URL)
        self.assertEqual(body["tags"], [{"id": self.novel.tags.get().id, "name": "romance", "slug": "romance"}])
        self.assertEqual(body["related_links"][0]["url"], "https://example.com/n1")
        self.assertEqual(body["chapter_count"], 2)  # drafts are not counted

    def test_tc_007_03_original_novel_has_null_translated_fields(self):
        """TC-007-03: type = ORIGINAL → original_title, original_language, translator are null."""
        response = APIClient().get(f"/api/v1/novels/{self.novel.id}/")

        body = response.json()
        self.assertEqual(body["type"], NovelType.ORIGINAL)
        self.assertIsNone(body["original_title"])
        self.assertIsNone(body["original_language"])
        self.assertIsNone(body["translator"])

    def test_guest_view_has_null_is_liked_and_is_not_owner(self):
        response = APIClient().get(f"/api/v1/novels/{self.novel.id}/")

        self.assertIsNone(response.json()["is_liked"])
        self.assertFalse(response.json()["is_owner"])

    def test_signed_in_view_has_boolean_is_liked(self):
        client = APIClient()
        client.force_login(create_user())

        response = client.get(f"/api/v1/novels/{self.novel.id}/")

        self.assertIs(response.json()["is_liked"], False)

    def test_tag_change_times_are_shown_only_to_owner(self):
        self.novel.tags_changed_at = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        self.novel.save()
        owner = APIClient()
        owner.force_login(self.writer)

        as_owner = owner.get(f"/api/v1/novels/{self.novel.id}/").json()
        as_guest = APIClient().get(f"/api/v1/novels/{self.novel.id}/").json()

        self.assertEqual(as_owner["tags_changed_at"], "2026-12-01T09:00:00Z")
        self.assertEqual(as_owner["next_tag_change_at"], "2026-12-08T09:00:00Z")
        self.assertIsNone(as_guest["tags_changed_at"])
        self.assertIsNone(as_guest["next_tag_change_at"])

    def test_hidden_novels_return_404(self):
        for state in [ModerationState.BANNED, ModerationState.DELETED]:
            with self.subTest(state=state):
                novel = create_novel(self.writer, state=state)

                response = APIClient().get(f"/api/v1/novels/{novel.id}/")

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_unknown_novel_returns_404(self):
        self.assertEqual(APIClient().get("/api/v1/novels/999999/").status_code, 404)


class RoleSwitchBackTests(TestCase):
    def test_tc_003_07_owner_back_to_reader_keeps_novels_public_but_loses_writer_actions(self):
        """TC-003-07: owner switches back to READER → novels stay public; writer-only endpoints → 403."""
        writer = create_writer()
        owner = APIClient()
        owner.force_login(writer)
        novel_id = owner.post("/api/v1/novels/", novel_payload(), format="json").json()["id"]

        owner.post("/api/v1/me/role/", {"role": "READER"}, format="json")

        self.assertEqual(APIClient().get(f"/api/v1/novels/{novel_id}/").status_code, 200)
        for method, url, body in [
            ("post", "/api/v1/novels/", novel_payload()),
            ("patch", f"/api/v1/novels/{novel_id}/", {"title": "New"}),
            ("delete", f"/api/v1/novels/{novel_id}/", None),
        ]:
            with self.subTest(method=method, url=url):
                response = getattr(owner, method)(url, body, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "WRITER_ROLE_REQUIRED")


class PublicNovelTests(TestCase):
    def test_tc_001_01_guest_reads_active_novel(self):
        """TC-001-01: guest GET /novels/{id}/ for an active novel → 200 NovelDetail."""
        novel = create_novel(create_writer(), title="Open to all")

        response = APIClient().get(f"/api/v1/novels/{novel.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Open to all")
        self.assertIn("chapter_count", response.json())
