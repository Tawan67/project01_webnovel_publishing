from datetime import UTC, datetime, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from novels.models import ModerationState
from novels.tests.factories import create_novel

BASE = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)


class HomeTests(TestCase):
    def test_tc_008_01_recently_updated_newest_first_max_20(self):
        """TC-008-01: recently_updated ordered by last_published_at desc, max 20."""
        writer = create_writer()
        for i in range(22):
            create_novel(writer, title=f"N{i}", last_published_at=BASE + timedelta(hours=i))

        response = APIClient().get("/api/v1/home/")

        self.assertEqual(response.status_code, 200)
        titles = [n["title"] for n in response.json()["recently_updated"]]
        self.assertEqual(titles, [f"N{i}" for i in range(21, 1, -1)])

    def test_recently_updated_skips_unpublished_and_hidden_novels(self):
        writer = create_writer()
        create_novel(writer, title="Visible", last_published_at=BASE)
        create_novel(writer, title="No chapters yet")
        create_novel(writer, title="Deleted", last_published_at=BASE, state=ModerationState.DELETED)
        create_novel(writer, title="Banned", last_published_at=BASE, state=ModerationState.BANNED)

        titles = [n["title"] for n in APIClient().get("/api/v1/home/").json()["recently_updated"]]

        self.assertEqual(titles, ["Visible"])

    def test_home_uses_novel_card_shape(self):
        create_novel(create_writer(email="w@gmail.com"), last_published_at=BASE)

        card = APIClient().get("/api/v1/home/").json()["recently_updated"][0]

        self.assertEqual(set(card), {"id", "title", "cover_url", "author_name", "writer", "type", "status", "rating",
                                     "tags", "total_reads", "total_likes", "last_published_at"})
        self.assertNotIn("w@gmail.com", str(card))

    def test_tc_008_02_liked_section_is_null_for_guests(self):
        """TC-008-02 (Phase 1 part): liked_recently_updated is null for guests, a list for users."""
        user = APIClient()
        user.force_login(create_user())

        self.assertIsNone(APIClient().get("/api/v1/home/").json()["liked_recently_updated"])
        self.assertEqual(user.get("/api/v1/home/").json()["liked_recently_updated"], [])
