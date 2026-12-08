from datetime import UTC, datetime, timedelta
from unittest import mock

from django.contrib.sessions.models import Session
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.tests.factories import create_chapter
from moderation.models import Ban, BanScope, BlockedEmail
from moderation.tests.helpers import ban, client_for
from novels.tests.factories import create_novel
from social.models import Comment

NOW = datetime(2026, 12, 7, 15, 20, tzinfo=UTC)


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


class CreateBanTests(TestCase):
    def setUp(self):
        self.admin = create_admin()
        self.client = client_for(self.admin)
        self.user = create_user(email="Spam@Gmail.com", display_name="Spammer")

    def _ban(self, **body):
        payload = {"user_id": self.user.id, "scope": "SITE", "novel_id": None, "reason": "Spam", "duration_days": 30}
        payload.update(body)
        return self.client.post("/api/v1/admin/bans/", payload, format="json")

    def test_tc_013_10_duration_sets_expires_at(self):
        """TC-013-10: duration_days = 7 → expires_at = +7 days; null → permanent."""
        with at(NOW):
            timed = self._ban(duration_days=7).json()
            permanent = self._ban(duration_days=None).json()

        self.assertEqual(timed["expires_at"], "2026-12-14T15:20:00Z")
        self.assertIsNone(permanent["expires_at"])
        self.assertEqual(timed["user"]["display_name"], "Spammer")
        self.assertEqual(timed["user_email"], "Spam@gmail.com")
        self.assertEqual(timed["created_by"]["id"], self.admin.id)
        self.assertEqual((timed["scope"], timed["novel"], timed["is_active"]), ("SITE", None, True))
        # The blocklist follows the longest ban: permanent.
        self.assertIsNone(BlockedEmail.objects.get(email="spam@gmail.com").expires_at)

    def test_tc_013_13_novel_scope_needs_novel_id(self):
        """TC-013-13: scope NOVEL without novel_id → 400; SITE with novel_id → 400."""
        novel = create_novel(create_writer())
        for body in ({"scope": "NOVEL", "novel_id": None}, {"scope": "SITE", "novel_id": novel.id}):
            with self.subTest(**body):
                response = self._ban(**body)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("novel_id", response.json()["error"]["details"])
        self.assertFalse(Ban.objects.exists())

    def test_tc_013_17_cannot_ban_admins_self_or_unknown(self):
        """TC-013-17: ban another admin, yourself, an unknown user or novel → 400."""
        cases = {
            "another admin": {"user_id": create_admin().id},
            "yourself": {"user_id": self.admin.id},
            "unknown user": {"user_id": 999999},
            "unknown novel": {"scope": "NOVEL", "novel_id": 999999},
            "zero days": {"duration_days": 0},
        }
        for name, body in cases.items():
            with self.subTest(name):
                response = self._ban(**body)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertFalse(Ban.objects.exists())

    def test_tc_013_06_site_ban_ends_session_and_blocks_email(self):
        """TC-013-06: site-wide ban → the user's session ends; /me/ → 403 ACCOUNT_BANNED; email blocklisted."""
        banned_client = client_for(self.user)
        self.assertEqual(banned_client.get("/api/v1/me/").status_code, 200)

        with at(NOW):
            self._ban(duration_days=30)
            response = banned_client.get("/api/v1/me/")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ACCOUNT_BANNED")
        self.assertEqual(response.json()["error"]["details"], {"expires_at": "2027-01-06T15:20:00Z"})
        self.assertTrue(BlockedEmail.objects.filter(email="spam@gmail.com").exists())
        self.assertFalse(Session.objects.filter(session_key=banned_client.cookies["sessionid"].value).exists())
        self.assertEqual(banned_client.get("/api/v1/me/").status_code, 401)  # signed out now

    def test_tc_013_14_ban_errors_carry_expires_at(self):
        """TC-013-14: details.expires_at is present, null for a permanent ban."""
        ban(self.user, BanScope.SITE)

        response = client_for(self.user).get("/api/v1/home/")  # any endpoint, even a public one

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"], {
            "code": "ACCOUNT_BANNED", "message": "This account is banned.", "details": {"expires_at": None},
        })


class LiftAndExpiryTests(TestCase):
    def setUp(self):
        self.admin = client_for(create_admin())
        self.user = create_user(email="back@gmail.com")

    def test_tc_013_12_lift_early(self):
        """TC-013-12: admin lifts a ban early → is_active false; email unblocked; user can sign in."""
        site_ban = ban(self.user, BanScope.SITE, days=30)

        response = self.admin.post(f"/api/v1/admin/bans/{site_ban.id}/lift/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["is_active"])
        self.assertIsNotNone(response.json()["lifted_at"])
        self.assertFalse(BlockedEmail.objects.exists())
        self.assertEqual(client_for(self.user).get("/api/v1/me/").status_code, 200)

    def test_lifting_one_of_two_site_bans_keeps_the_block(self):
        short, permanent = ban(self.user, BanScope.SITE, days=3), ban(self.user, BanScope.SITE)

        self.admin.post(f"/api/v1/admin/bans/{permanent.id}/lift/")

        self.assertEqual(BlockedEmail.objects.get().expires_at, short.expires_at)
        self.assertEqual(client_for(self.user).get("/api/v1/me/").status_code, 403)

    def test_tc_013_16_expired_ban_needs_no_job(self):
        """TC-013-16: after expires_at, before expire_bans() runs: the user is back and the email is free."""
        from moderation.services import is_email_blocked

        with at(NOW):
            ban(self.user, BanScope.SITE, days=7)
        novel = create_novel(create_writer())
        with at(NOW):
            ban(self.user, BanScope.NOVEL, novel=novel, days=7)
        client = client_for(self.user)

        with at(NOW + timedelta(days=7, seconds=1)):
            me = client.get("/api/v1/me/")
            novel_page = client.get(f"/api/v1/novels/{novel.id}/")
            blocked = is_email_blocked("back@gmail.com")

        self.assertEqual((me.status_code, novel_page.status_code), (200, 200))
        self.assertFalse(blocked)
        self.assertTrue(BlockedEmail.objects.exists())  # the row is only cleaned up by the job

    def test_list_bans_with_filters(self):
        other = create_user()
        site = ban(self.user, BanScope.SITE)
        lifted = ban(other, BanScope.SITE)
        self.admin.post(f"/api/v1/admin/bans/{lifted.id}/lift/")

        active = self.admin.get("/api/v1/admin/bans/?active=true").json()
        by_user = self.admin.get(f"/api/v1/admin/bans/?user_id={other.id}").json()
        novel_scope = self.admin.get("/api/v1/admin/bans/?scope=NOVEL").json()

        self.assertEqual([b["id"] for b in active["results"]], [site.id])
        self.assertEqual([b["id"] for b in by_user["results"]], [lifted.id])
        self.assertEqual(novel_scope["count"], 0)


class SiteBanHidesContentTests(TestCase):
    def test_tc_013_09_site_banned_users_content_is_hidden_and_restored(self):
        """TC-013-09: a site-banned user's novels, chapters and comments are hidden; restored after lift."""
        writer = create_writer()
        novel = create_novel(writer, last_published_at="2026-12-07T13:00:00Z")
        chapter = create_chapter(novel, 1)
        other_chapter = create_chapter(create_novel(create_writer()), 1)
        Comment.objects.create(chapter=other_chapter, user=writer, body="by the banned writer")
        guest = APIClient()

        def visible():
            home = [n["id"] for n in guest.get("/api/v1/home/").json()["recently_updated"]]
            comments = guest.get(f"/api/v1/chapters/{other_chapter.id}/comments/").json()["count"]
            return (guest.get(f"/api/v1/novels/{novel.id}/").status_code,
                    guest.get(f"/api/v1/chapters/{chapter.id}/").status_code,
                    guest.get(f"/api/v1/chapters/{chapter.id}/comments/").status_code,
                    novel.id in home, comments)

        site_ban = ban(writer, BanScope.SITE)
        self.assertEqual(visible(), (404, 404, 404, False, 0))

        client_for(create_admin()).post(f"/api/v1/admin/bans/{site_ban.id}/lift/")
        self.assertEqual(visible(), (200, 200, 200, True, 1))
