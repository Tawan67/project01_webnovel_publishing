from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.models import Chapter
from chapters.tests.factories import create_chapter
from moderation.tests.helpers import client_for
from novels.models import ModerationState, Novel
from novels.tests.factories import create_novel


class AdminNovelModerationTests(TestCase):
    def setUp(self):
        self.admin = client_for(create_admin())
        self.writer = create_writer()
        self.novel = create_novel(self.writer, title="Plagiarised", last_published_at="2026-12-07T13:00:00Z")
        self.chapter = create_chapter(self.novel, 1)

    def _visible_to_guest(self):
        guest = APIClient()
        home = [n["id"] for n in guest.get("/api/v1/home/").json()["recently_updated"]]
        return {
            "novel": guest.get(f"/api/v1/novels/{self.novel.id}/").status_code,
            "chapters": guest.get(f"/api/v1/novels/{self.novel.id}/chapters/").status_code,
            "chapter": guest.get(f"/api/v1/chapters/{self.chapter.id}/").status_code,
            "home": self.novel.id in home,
        }

    def test_tc_013_01_ban_novel_hides_it_everywhere(self):
        """TC-013-01: admin bans a novel → state BANNED; 404 for others; absent from Home."""
        response = self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {"reason": "Plagiarism"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": self.novel.id, "state": "BANNED"})
        self.assertEqual(self._visible_to_guest(), {"novel": 404, "chapters": 404, "chapter": 404, "home": False})
        self.assertEqual(client_for(self.writer).get(f"/api/v1/novels/{self.novel.id}/").status_code, 404)

    def test_tc_013_02_unban_restores_the_novel(self):
        """TC-013-02: admin unbans the novel → visible again everywhere."""
        self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {}, format="json")

        response = self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/unban/")

        self.assertEqual(response.json(), {"id": self.novel.id, "state": "ACTIVE"})
        self.assertEqual(self._visible_to_guest(), {"novel": 200, "chapters": 200, "chapter": 200, "home": True})

    def test_tc_013_03_admin_deletes_novel_and_chapter(self):
        """TC-013-03: admin deletes a novel / chapter → hidden (state DELETED)."""
        other = create_novel(self.writer)

        chapter_response = self.admin.delete(f"/api/v1/admin/chapters/{self.chapter.id}/")
        novel_response = self.admin.delete(f"/api/v1/admin/novels/{other.id}/")

        self.assertEqual((chapter_response.status_code, novel_response.status_code), (204, 204))
        self.assertEqual(Chapter.objects.get(pk=self.chapter.pk).state, ModerationState.DELETED)
        self.assertEqual(Novel.objects.get(pk=other.pk).state, ModerationState.DELETED)
        self.assertEqual(APIClient().get(f"/api/v1/chapters/{self.chapter.id}/").status_code, 404)
        self.assertEqual(APIClient().get(f"/api/v1/novels/{other.id}/").status_code, 404)
        # Deleted content cannot be unbanned back into view.
        self.assertEqual(self.admin.post(f"/api/v1/admin/novels/{other.id}/unban/").status_code, 404)

    def test_tc_013_04_ban_one_chapter(self):
        """TC-013-04: admin bans one chapter → that chapter 404; others OK; prev/next skip it."""
        second, third = create_chapter(self.novel, 2), create_chapter(self.novel, 3)

        response = self.admin.post(f"/api/v1/admin/chapters/{second.id}/ban/", {"reason": "Spam"}, format="json")

        self.assertEqual(response.json(), {"id": second.id, "state": "BANNED"})
        guest = APIClient()
        self.assertEqual(guest.get(f"/api/v1/chapters/{second.id}/").status_code, 404)
        first = guest.get(f"/api/v1/chapters/{self.chapter.id}/").json()
        self.assertEqual(first["next"]["id"], third.id)
        listed = [c["id"] for c in guest.get(f"/api/v1/novels/{self.novel.id}/chapters/").json()]
        self.assertEqual(listed, [self.chapter.id, third.id])

        self.admin.post(f"/api/v1/admin/chapters/{second.id}/unban/")
        self.assertEqual(guest.get(f"/api/v1/chapters/{second.id}/").status_code, 200)

    def test_ban_logs_a_security_event(self):
        with self.assertLogs("security", level="INFO") as logs:
            self.admin.post(f"/api/v1/admin/novels/{self.novel.id}/ban/", {"reason": "x"}, format="json")

        self.assertTrue(any(f"novel_ban " in line and f"novel_id={self.novel.id}" in line for line in logs.output))

    def test_reader_cannot_moderate(self):
        response = client_for(create_user()).post(f"/api/v1/admin/novels/{self.novel.id}/ban/")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ADMIN_REQUIRED")
