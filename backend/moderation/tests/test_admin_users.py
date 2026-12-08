from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Role
from accounts.tests.factories import create_admin, create_user, create_writer
from moderation.models import Ban, BanScope


class AdminUserListTests(TestCase):
    def setUp(self):
        self.admin = create_admin(email="boss@example.com", display_name="Boss")
        self.client = APIClient()
        self.client.force_login(self.admin)
        self.reader = create_user(email="ploy@gmail.com", display_name="Ploy")
        self.writer = create_writer(email="tawan@gmail.com", display_name="Tawan")
        self.banned = create_user(email="spam@gmail.com", display_name="Spammer")
        self.ban = Ban.objects.create(user=self.banned, scope=BanScope.SITE, reason="Spam", created_by=self.admin,
                                      expires_at=timezone.now() + timedelta(days=7))

    def emails(self, query=""):
        response = self.client.get(f"/api/v1/admin/users/{query}")
        self.assertEqual(response.status_code, 200)
        return sorted(u["email"] for u in response.json()["results"])

    def test_tc_017_04_users_listed_with_email_and_ban(self):
        """TC-017-04: admin lists users with email; the site ban is shown."""
        results = {u["email"]: u for u in self.client.get("/api/v1/admin/users/").json()["results"]}

        self.assertEqual(set(results), {"boss@example.com", "ploy@gmail.com", "tawan@gmail.com", "spam@gmail.com"})
        self.assertEqual(set(results["tawan@gmail.com"]),
                         {"id", "email", "display_name", "active_role", "is_admin", "date_joined", "active_site_ban"})
        self.assertIsNone(results["tawan@gmail.com"]["active_site_ban"])
        self.assertEqual(results["spam@gmail.com"]["active_site_ban"]["id"], self.ban.id)
        self.assertEqual(results["spam@gmail.com"]["active_site_ban"]["reason"], "Spam")

    def test_tc_017_04_filters(self):
        """TC-017-04: q matches email or display name; role and banned filter."""
        self.assertEqual(self.emails("?q=TAWAN"), ["tawan@gmail.com"])
        self.assertEqual(self.emails("?q=ploy@"), ["ploy@gmail.com"])
        self.assertEqual(self.emails("?role=WRITER"), ["tawan@gmail.com"])
        self.assertEqual(self.emails("?role=ADMIN"), ["boss@example.com"])
        self.assertEqual(self.emails(f"?role={Role.READER}"), ["ploy@gmail.com", "spam@gmail.com"])
        self.assertEqual(self.emails("?banned=true"), ["spam@gmail.com"])
        self.assertNotIn("spam@gmail.com", self.emails("?banned=false"))

    def test_lifted_or_expired_ban_is_not_shown(self):
        Ban.objects.filter(pk=self.ban.pk).update(expires_at=timezone.now() - timedelta(seconds=1))

        self.assertNotIn("spam@gmail.com", self.emails("?banned=true"))

    def test_non_admin_gets_403(self):
        client = APIClient()
        client.force_login(self.writer)

        response = client.get("/api/v1/admin/users/")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ADMIN_REQUIRED")
