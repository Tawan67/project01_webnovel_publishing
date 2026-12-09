"""GET /writers/{id}/ — Writer info page (req_016)."""

from datetime import datetime, timezone as dt_timezone

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from moderation.models import Ban, BanScope
from novels.models import ModerationState
from novels.tests.factories import create_novel

JOINED = datetime(2026, 12, 1, 3, 0, tzinfo=dt_timezone.utc)


def get_writer(user_id):
    return APIClient().get(f"/api/v1/writers/{user_id}/")


class WriterInfoTests(TestCase):
    def test_tc_016_01_writer_info_counts_visible_novels_only(self):
        """TC-016-01: writer, novel_count (visible novels only), total_likes, joined_at."""
        writer = create_writer(display_name="Tawan", date_joined=JOINED)
        create_novel(writer, total_likes=10)
        create_novel(writer, total_likes=5)
        create_novel(writer, total_likes=100, state=ModerationState.BANNED)
        create_novel(writer, total_likes=1000, state=ModerationState.DELETED)
        create_novel(create_writer(), total_likes=7)

        response = get_writer(writer.id)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "writer": {"id": writer.id, "display_name": "Tawan", "avatar_url": writer.avatar_url},
            "novel_count": 2,
            "total_likes": 15,
            "joined_at": "2026-12-01T03:00:00Z",
        })

    def test_tc_016_01_writer_without_novels(self):
        """TC-016-01: a user with no visible novels → 200 with zero counts."""
        response = get_writer(create_user().id)

        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()["novel_count"], response.json()["total_likes"]), (0, 0))

    def test_tc_016_03_unknown_inactive_or_site_banned_writer_is_404(self):
        """TC-016-03: unknown id / deactivated / site-banned writer → 404."""
        banned = create_writer()
        Ban.objects.create(user=banned, scope=BanScope.SITE)
        inactive = create_writer(is_active=False)

        for user_id in (999999, banned.id, inactive.id):
            with self.subTest(user_id=user_id):
                response = get_writer(user_id)

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")
