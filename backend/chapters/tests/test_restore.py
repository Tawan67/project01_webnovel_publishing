from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_writer
from chapters.models import Chapter
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel

NOW = datetime(2026, 12, 8, 3, 0, tzinfo=UTC)


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


class ChapterRestoreTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self.client = client_for(self.writer)
        self.novel = create_novel(self.writer)
        self.first, self.second, self.third = (create_chapter(self.novel, i) for i in (1, 2, 3))

    def _delete(self, chapter, when=NOW):
        with at(when):
            self.assertEqual(self.client.delete(f"/api/v1/chapters/{chapter.id}/").status_code, 204)

    def _restore(self, chapter, when):
        with at(when):
            return self.client.post(f"/api/v1/chapters/{chapter.id}/restore/")

    def test_tc_029_06_list_and_restore_a_deleted_chapter(self):
        """TC-029-06: ?include=deleted lists it with restore_until; after restore it is readable and in prev / next."""
        self._delete(self.second)
        with at(NOW + timedelta(hours=2)):
            deleted = self.client.get(f"/api/v1/novels/{self.novel.id}/chapters/?include=deleted").json()
            for_guest = APIClient().get(f"/api/v1/novels/{self.novel.id}/chapters/?include=deleted").json()

        self.assertEqual([(c["id"], c["restore_until"]) for c in deleted], [(self.second.id, "2026-12-11T03:00:00Z")])
        self.assertEqual([c["id"] for c in for_guest], [self.first.id, self.third.id])  # normal list for others
        self.assertEqual(APIClient().get(f"/api/v1/chapters/{self.first.id}/").json()["next"]["id"], self.third.id)

        response = self._restore(self.second, NOW + timedelta(hours=2))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], self.second.id)
        guest = APIClient()
        self.assertEqual(guest.get(f"/api/v1/chapters/{self.second.id}/").status_code, 200)
        self.assertEqual(guest.get(f"/api/v1/chapters/{self.first.id}/").json()["next"]["id"], self.second.id)

    def test_tc_029_07_expired_admin_deleted_or_novel_deleted(self):
        """TC-029-07: after 72 h → 409; admin-deleted → 404; novel deleted → 404; not deleted → 404."""
        self._delete(self.first)
        late = self._restore(self.first, NOW + timedelta(hours=72))
        self.assertEqual(late.status_code, 409)
        self.assertEqual(late.json()["error"]["code"], "RESTORE_EXPIRED")

        with at(NOW):
            client_for(create_admin()).delete(f"/api/v1/admin/chapters/{self.second.id}/")
        self.assertEqual(self._restore(self.second, NOW + timedelta(hours=1)).status_code, 404)

        self.assertEqual(self._restore(self.third, NOW).status_code, 404)  # not deleted

        self._delete(self.third)
        with at(NOW):
            self.client.delete(f"/api/v1/novels/{self.novel.id}/")
        self.assertEqual(self._restore(self.third, NOW + timedelta(hours=1)).status_code, 404)

    def test_tc_029_08_novel_restore_keeps_separately_deleted_chapters_deleted(self):
        """TC-029-08: a chapter deleted on its own stays deleted after the novel is restored."""
        self._delete(self.second)
        with at(NOW + timedelta(hours=1)):
            self.client.delete(f"/api/v1/novels/{self.novel.id}/")
            self.client.post(f"/api/v1/novels/{self.novel.id}/restore/")

        listed = [c["id"] for c in APIClient().get(f"/api/v1/novels/{self.novel.id}/chapters/").json()]
        self.assertEqual(listed, [self.first.id, self.third.id])
        self.assertEqual(Chapter.objects.get(pk=self.second.pk).state, ModerationState.DELETED)
        # Still restorable in its own window.
        self.assertEqual(self._restore(self.second, NOW + timedelta(hours=2)).status_code, 200)

    def test_tc_029_05_other_writer_cannot_restore_chapter(self):
        self._delete(self.first)

        response = client_for(create_writer()).post(f"/api/v1/chapters/{self.first.id}/restore/")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
