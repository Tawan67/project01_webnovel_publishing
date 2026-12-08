from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase

from accounts.tests.factories import create_user
from moderation.jobs import expire_bans
from moderation.models import BanScope, BlockedEmail
from moderation.tests.helpers import ban

NOW = datetime(2026, 12, 7, 15, 20, tzinfo=UTC)


class ExpireBansTests(TestCase):
    def test_tc_013_11_expire_bans_cleans_up_ended_blocks_only(self):
        """TC-013-11: after expires_at the email leaves the blocklist; permanent bans are untouched."""
        timed, permanent = create_user(email="timed@gmail.com"), create_user(email="forever@gmail.com")
        with mock.patch("django.utils.timezone.now", return_value=NOW):
            ban(timed, BanScope.SITE, days=7)
            ban(permanent, BanScope.SITE)

        with mock.patch("django.utils.timezone.now", return_value=NOW + timedelta(days=6)):
            self.assertEqual(expire_bans(), 0)
        with mock.patch("django.utils.timezone.now", return_value=NOW + timedelta(days=7)):
            removed = expire_bans()
            again = expire_bans()  # idempotent

        self.assertEqual((removed, again), (1, 0))
        self.assertEqual(list(BlockedEmail.objects.values_list("email", flat=True)), ["forever@gmail.com"])
