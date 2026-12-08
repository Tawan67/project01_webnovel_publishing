from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from novels.tests.factories import create_novel
from stats.models import ChapterRead

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
ANON = "0123456789abcdef0123456789abcdef"


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


class ChapterReadTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self.novel = create_novel(self.writer)
        self.chapter = create_chapter(self.novel, 1)
        self.url = f"/api/v1/chapters/{self.chapter.id}/"

    def _open(self, client, times, when):
        with at(when):
            for _ in range(times):
                self.assertEqual(client.get(self.url).status_code, 200)

    def test_tc_008_10_signed_in_user_counted_once_per_24h(self):
        """TC-008-10: same user opens the chapter 5 times within 24 h → 1 read; again after 24 h → 2."""
        user = create_user()
        client = APIClient()
        client.force_login(user)

        self._open(client, 5, NOW)
        self._open(client, 1, NOW + timedelta(hours=23, minutes=59))
        self.assertEqual(ChapterRead.objects.filter(chapter=self.chapter, user=user).count(), 1)
        self._open(client, 1, NOW + timedelta(hours=24, minutes=1))

        self.assertEqual(ChapterRead.objects.filter(chapter=self.chapter, user=user).count(), 2)

    def test_tc_008_10_guest_counted_once_per_24h_by_anon_id(self):
        """TC-008-10: same anon_id 5 times within 24 h → 1 read; after 24 h → 2; another guest → 3."""
        client = APIClient()
        client.cookies["anon_id"] = ANON

        self._open(client, 5, NOW)
        self._open(client, 1, NOW + timedelta(hours=25))
        self._open(APIClient(), 1, NOW + timedelta(hours=25))

        self.assertEqual(ChapterRead.objects.filter(anonymous_id=ANON, user__isnull=True).count(), 2)
        self.assertEqual(ChapterRead.objects.filter(chapter=self.chapter).count(), 3)

    def test_tc_008_11_guest_gets_anon_id_cookie(self):
        """TC-008-11: guest without anon_id → HttpOnly, SameSite=Lax cookie; the next request reuses it."""
        client = APIClient()

        response = client.get(self.url)

        cookie = response.cookies["anon_id"]
        self.assertRegex(cookie.value, r"^[0-9a-f]{32}$")
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(ChapterRead.objects.get().anonymous_id, cookie.value)
        self.assertNotIn("anon_id", client.get(self.url).cookies)  # kept, not replaced

    def test_tc_008_11_malformed_anon_id_is_replaced(self):
        """TC-008-11: a forged / malformed anon_id is replaced, never stored."""
        client = APIClient()
        client.cookies["anon_id"] = "x' OR 1=1 --"

        response = client.get(self.url)

        new_id = response.cookies["anon_id"].value
        self.assertRegex(new_id, r"^[0-9a-f]{32}$")
        self.assertEqual(list(ChapterRead.objects.values_list("anonymous_id", flat=True)), [new_id])

    def test_tc_008_12_total_reads_follows_recorded_reads(self):
        """TC-008-12: Novel.total_reads +1 per recorded read (not per open)."""
        other_chapter = create_chapter(self.novel, 2)
        client = APIClient()
        client.cookies["anon_id"] = ANON
        with at(NOW):
            client.get(self.url)
            client.get(self.url)
            client.get(f"/api/v1/chapters/{other_chapter.id}/")

        self.novel.refresh_from_db()
        self.assertEqual(self.novel.total_reads, 2)
        self.assertEqual(APIClient().get(f"/api/v1/novels/{self.novel.id}/").json()["total_reads"], 2)

    def test_tc_008_12_owner_opening_unpublished_chapter_records_nothing(self):
        """TC-008-12: the owner opening a draft / scheduled chapter is not a read."""
        draft = create_chapter(self.novel, 2, status=ChapterStatus.DRAFT)
        client = APIClient()
        client.force_login(self.writer)

        response = client.get(f"/api/v1/chapters/{draft.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(ChapterRead.objects.exists())
        self.novel.refresh_from_db()
        self.assertEqual(self.novel.total_reads, 0)

    def test_hidden_chapter_is_not_counted(self):
        draft = create_chapter(self.novel, 2, status=ChapterStatus.DRAFT)

        response = APIClient().get(f"/api/v1/chapters/{draft.id}/")

        self.assertEqual(response.status_code, 404)
        self.assertFalse(ChapterRead.objects.exists())

    def test_other_pages_do_not_set_the_cookie(self):
        response = APIClient().get("/api/v1/home/")

        self.assertNotIn("anon_id", response.cookies)
