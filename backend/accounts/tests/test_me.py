from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Theme
from accounts.tests.factories import create_user


class MeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = create_user(email="tawan@gmail.com", display_name="Tawan")

    def test_tc_002_06_guest_gets_401(self):
        """TC-002-06: GET /me/ as guest → 401 NOT_AUTHENTICATED."""
        response = self.client.get("/api/v1/me/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")

    def test_tc_002_06_signed_in_user_gets_me(self):
        """TC-002-06: GET /me/ signed in → 200 with the Me object and the Google email."""
        self.client.force_login(self.user)

        response = self.client.get("/api/v1/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.json()),
            {"id", "email", "display_name", "avatar_url", "active_role", "is_admin", "theme",
             "age_confirmed", "date_joined"},
        )
        self.assertEqual(response.json()["email"], "tawan@gmail.com")

    def test_tc_002_07_patch_cannot_change_email(self):
        """TC-002-07: PATCH /me/ with a new email → email unchanged."""
        self.client.force_login(self.user)

        response = self.client.patch("/api/v1/me/", {"email": "other@gmail.com"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "tawan@gmail.com")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "tawan@gmail.com")

    def test_patch_updates_display_name_and_theme(self):
        """PATCH /me/ changes the editable fields (display_name, theme)."""
        self.client.force_login(self.user)

        response = self.client.patch("/api/v1/me/", {"display_name": "Tawan T.", "theme": "DARK"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, "Tawan T.")
        self.assertEqual(self.user.theme, Theme.DARK)

    def test_patch_cannot_make_user_admin_or_writer(self):
        """PATCH /me/ ignores read-only fields such as is_admin and active_role."""
        self.client.force_login(self.user)

        self.client.patch("/api/v1/me/", {"is_admin": True, "active_role": "WRITER"}, format="json")

        self.user.refresh_from_db()
        self.assertFalse(self.user.is_admin)
        self.assertEqual(self.user.active_role, "READER")

    def test_patch_without_csrf_token_is_rejected(self):
        """PATCH /me/ follows TC-G-04: no X-CSRFToken → 403."""
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.patch("/api/v1/me/", {"display_name": "X"}, format="json")

        self.assertEqual(response.status_code, 403)


class LogoutTests(TestCase):
    def test_tc_002_08_logout_then_me_is_401(self):
        """TC-002-08: POST /auth/logout/ → 204, then GET /me/ → 401."""
        client = APIClient()
        client.force_login(create_user())

        logout = client.post("/api/v1/auth/logout/")
        me = client.get("/api/v1/me/")

        self.assertEqual(logout.status_code, 204)
        self.assertEqual(me.status_code, 401)

    def test_logout_as_guest_is_401(self):
        response = APIClient().post("/api/v1/auth/logout/")

        self.assertEqual(response.status_code, 401)


class CsrfCookieTests(TestCase):
    def test_csrf_endpoint_sets_cookie(self):
        """GET /auth/csrf/ → 204 and a csrftoken cookie."""
        response = APIClient().get("/api/v1/auth/csrf/")

        self.assertEqual(response.status_code, 204)
        self.assertIn("csrftoken", response.cookies)

    def test_csrf_cookie_from_endpoint_allows_writes(self):
        """The cookie from /auth/csrf/ works as X-CSRFToken for a signed-in write."""
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(create_user())
        token = client.get("/api/v1/auth/csrf/").cookies["csrftoken"].value

        response = client.patch("/api/v1/me/", {"theme": "LIGHT"}, format="json", HTTP_X_CSRFTOKEN=token)

        self.assertEqual(response.status_code, 200)
