"""GET /admin/banned-content/: banned novels / chapters an admin can unban (req_013 gap, req_024 Part 6)."""

from django.test import TestCase

from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.tests.factories import create_chapter
from moderation.tests.helpers import client_for
from novels.tests.factories import create_novel

URL = "/api/v1/admin/banned-content/"


class BannedContentTests(TestCase):
    def setUp(self):
        self.admin = client_for(create_admin())
        self.writer = create_writer(display_name="Mira")
        self.novel = create_novel(self.writer, title="Dark Magic Academy")
        self.chapter = create_chapter(self.novel, 1, title="The Exam")

    def test_tc_024_12_lists_banned_novels_until_unbanned(self):
        """TC-024-12: banned novel listed with its writer; gone after unban."""
        self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {}, format="json")

        listed = self.admin.get(URL).json()
        self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/unban/", format="json")
        after = self.admin.get(URL).json()

        self.assertEqual(listed["count"], 1)
        row = listed["results"][0]
        self.assertEqual((row["type"], row["id"], row["title"], row["novel"]),
                         ("NOVEL", self.novel.id, "Dark Magic Academy", None))
        self.assertEqual(row["writer"]["display_name"], "Mira")
        self.assertIn("updated_at", row)
        self.assertEqual(after["count"], 0)

    def test_tc_024_12_lists_banned_chapters_with_their_novel(self):
        """TC-024-12: ?type=CHAPTER lists banned chapters with the novel; novels are not mixed in."""
        self.admin.post(f"/api/v1/admin/chapters/{self.chapter.id}/ban/", {}, format="json")

        chapters = self.admin.get(URL + "?type=CHAPTER").json()["results"]
        novels = self.admin.get(URL + "?type=NOVEL").json()["results"]

        self.assertEqual([(c["type"], c["id"], c["title"]) for c in chapters], [("CHAPTER", self.chapter.id, "The Exam")])
        self.assertEqual(chapters[0]["novel"], {"id": self.novel.id, "title": "Dark Magic Academy"})
        self.assertEqual(chapters[0]["writer"]["display_name"], "Mira")
        self.assertEqual(novels, [])

    def test_tc_024_12_deleted_content_is_not_listed(self):
        """TC-024-12: deleted items never appear (unban would 404 on them)."""
        self.admin.post(f"/api/v1/admin/chapters/{self.chapter.id}/ban/", {}, format="json")
        self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {}, format="json")
        self.admin.delete(f"/api/v1/admin/chapters/{self.chapter.id}/")
        self.admin.delete(f"/api/v1/admin/novels/{self.novel.id}/")

        self.assertEqual(self.admin.get(URL + "?type=CHAPTER").json()["count"], 0)
        self.assertEqual(self.admin.get(URL).json()["count"], 0)

    def test_tc_024_12_non_admin_gets_403(self):
        response = client_for(create_user()).get(URL)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ADMIN_REQUIRED")
