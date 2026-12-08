from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_writer
from chapters.tests.factories import create_chapter
from novels.models import ModerationState, Novel
from novels.tests.factories import create_novel

NOW = datetime(2026, 12, 8, 3, 0, tzinfo=UTC)


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


class NovelRestoreTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self.client = client_for(self.writer)
        self.novel = create_novel(self.writer, title="Oops", total_likes=4, total_reads=9)
        self.chapter = create_chapter(self.novel, 1)

    def _delete(self, when=NOW):
        with at(when):
            self.assertEqual(self.client.delete(f"/api/v1/novels/{self.novel.id}/").status_code, 204)

    def _restore(self, when):
        with at(when):
            return self.client.post(f"/api/v1/novels/{self.novel.id}/restore/")

    def test_tc_029_01_deleted_novel_is_listed_with_deadline(self):
        """TC-029-01: GET /me/novels/?deleted=true lists it with deleted_at and restore_until (+72 h)."""
        self._delete()

        with at(NOW + timedelta(hours=1)):
            deleted = self.client.get("/api/v1/me/novels/?deleted=true").json()
            active = self.client.get("/api/v1/me/novels/").json()

        self.assertEqual([n["id"] for n in deleted["results"]], [self.novel.id])
        self.assertEqual(deleted["results"][0]["deleted_at"], "2026-12-08T03:00:00Z")
        self.assertEqual(deleted["results"][0]["restore_until"], "2026-12-11T03:00:00Z")
        self.assertEqual(active["count"], 0)
        novel = Novel.objects.get(pk=self.novel.pk)
        self.assertEqual((novel.state, novel.deleted_by), (ModerationState.DELETED, self.writer))

    def test_tc_029_02_restore_within_72h_brings_everything_back(self):
        """TC-029-02: restore within 72 h → 200 NovelDetail; novel, chapters, likes and reads visible again."""
        self._delete()

        response = self._restore(NOW + timedelta(hours=71, minutes=59))

        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()["id"], response.json()["total_likes"], response.json()["total_reads"]),
                         (self.novel.id, 4, 9))
        guest = APIClient()
        self.assertEqual(guest.get(f"/api/v1/novels/{self.novel.id}/").status_code, 200)
        self.assertEqual(guest.get(f"/api/v1/chapters/{self.chapter.id}/").status_code, 200)
        novel = Novel.objects.get(pk=self.novel.pk)
        self.assertEqual((novel.state, novel.deleted_at, novel.deleted_by), (ModerationState.ACTIVE, None, None))

    def test_tc_029_03_restore_after_72h_is_rejected(self):
        """TC-029-03: 72 h + 1 s → 409 RESTORE_EXPIRED with restore_until; still deleted; not listed."""
        self._delete()
        late = NOW + timedelta(hours=72, seconds=1)

        response = self._restore(late)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "RESTORE_EXPIRED")
        self.assertEqual(response.json()["error"]["details"], {"restore_until": "2026-12-11T03:00:00Z"})
        self.assertEqual(Novel.objects.get(pk=self.novel.pk).state, ModerationState.DELETED)
        with at(late):
            self.assertEqual(self.client.get("/api/v1/me/novels/?deleted=true").json()["count"], 0)

    def test_tc_029_04_admin_deletion_cannot_be_restored(self):
        """TC-029-04: deleted by an admin (also after the writer deleted it) → not listed; restore → 404."""
        admin = client_for(create_admin())
        other = create_novel(self.writer)
        self._delete()
        with at(NOW):
            admin.delete(f"/api/v1/admin/novels/{other.id}/")
            self.assertEqual(admin.delete(f"/api/v1/admin/novels/{self.novel.id}/").status_code, 204)

        with at(NOW + timedelta(hours=1)):
            listed = self.client.get("/api/v1/me/novels/?deleted=true").json()
            responses = [self.client.post(f"/api/v1/novels/{n.id}/restore/") for n in (self.novel, other)]

        self.assertEqual(listed["count"], 0)
        self.assertEqual([r.status_code for r in responses], [404, 404])

    def test_active_novel_cannot_be_restored(self):
        self.assertEqual(self._restore(NOW).status_code, 404)

    def test_tc_029_05_other_writer_cannot_restore(self):
        """TC-029-05: another writer → 403 NOT_OWNER (guest / reader covered by the access matrix)."""
        self._delete()

        response = client_for(create_writer()).post(f"/api/v1/novels/{self.novel.id}/restore/")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.assertEqual(Novel.objects.get(pk=self.novel.pk).state, ModerationState.DELETED)

    def test_restore_is_logged(self):
        self._delete()
        with self.assertLogs("security", level="INFO") as logs:
            self._restore(NOW + timedelta(hours=1))

        self.assertTrue(any("novel_restored" in line for line in logs.output))
