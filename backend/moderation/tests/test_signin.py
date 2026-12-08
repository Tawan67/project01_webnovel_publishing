from datetime import UTC, datetime
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from accounts.tests.factories import create_user
from accounts.tests.google import fake_google_app, google_profile, google_sign_in
from moderation.models import BanScope, BlockedEmail
from moderation.tests.helpers import ban

NOW = datetime(2026, 12, 7, 15, 20, tzinfo=UTC)


@fake_google_app
class BannedSignInTests(TestCase):
    def test_tc_013_07_site_banned_user_cannot_sign_in(self):
        """TC-013-07: a site-banned user signs in via Google → /banned?until=...; not signed in."""
        user = create_user(email="banned@gmail.com")
        with mock.patch("django.utils.timezone.now", return_value=NOW):
            ban(user, BanScope.SITE, days=7)
        client = APIClient()

        with mock.patch("django.utils.timezone.now", return_value=NOW):
            response = google_sign_in(client, google_profile(email="banned@gmail.com"), next_url="/novels/12")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/banned?until=2026-12-14T15:20:00Z")
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)

    def test_tc_013_07_permanent_ban(self):
        user = create_user(email="forever@gmail.com")
        ban(user, BanScope.SITE)

        response = google_sign_in(APIClient(), google_profile(email="forever@gmail.com"))

        self.assertEqual(response["Location"], "/banned?until=permanent")

    def test_tc_013_08_blocklisted_email_cannot_sign_up(self):
        """TC-013-08: new Google sign-up with a blocklisted email → /banned?reason=email_blocked; no user created."""
        BlockedEmail.objects.create(email="blocked@gmail.com", expires_at=None)
        client = APIClient()

        response = google_sign_in(client, google_profile(sub="3003", email="Blocked@Gmail.com"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/banned?reason=email_blocked")
        self.assertFalse(User.objects.filter(email__iexact="blocked@gmail.com").exists())
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)

    def test_expired_block_allows_sign_up(self):
        BlockedEmail.objects.create(email="old@gmail.com", expires_at=datetime(2020, 1, 1, tzinfo=UTC))

        google_sign_in(APIClient(), google_profile(sub="4004", email="old@gmail.com"))

        self.assertTrue(User.objects.filter(email="old@gmail.com").exists())

    def test_novel_ban_does_not_stop_sign_in(self):
        from novels.tests.factories import create_novel

        user = create_user(email="reader@gmail.com")
        ban(user, BanScope.NOVEL, novel=create_novel(create_user()))
        client = APIClient()

        google_sign_in(client, google_profile(email="reader@gmail.com"))

        self.assertEqual(client.get("/api/v1/me/").status_code, 200)
