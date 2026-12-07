from datetime import UTC, datetime

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.tests.factories import create_user

CSRF_SECRET = "a" * 32


@override_settings(ROOT_URLCONF="api.tests.urls")
class DatetimeFormatTests(TestCase):
    def test_tc_g_01_datetime_is_iso_8601_utc_with_z(self):
        """TC-G-01: datetimes in responses are ISO 8601 UTC ending in Z."""
        user = create_user(date_joined=datetime(2026, 12, 7, 13, 0, tzinfo=UTC))

        response = APIClient().get(f"/api/v1/_test/users/{user.pk}/")

        self.assertEqual(response.json()["date_joined"], "2026-12-07T13:00:00Z")


@override_settings(ROOT_URLCONF="api.tests.urls")
class CsrfTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.force_login(create_user())

    def test_tc_g_04_write_without_csrf_token_is_rejected(self):
        """TC-G-04: signed-in POST / PATCH / DELETE without X-CSRFToken → 403."""
        for method in ["post", "patch", "delete"]:
            with self.subTest(method=method):
                response = getattr(self.client, method)("/api/v1/_test/signed-in/", {}, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "PERMISSION_DENIED")

    def test_tc_g_04_write_with_csrf_token_is_allowed(self):
        """TC-G-04: the same requests succeed when X-CSRFToken matches the csrftoken cookie."""
        self.client.cookies["csrftoken"] = CSRF_SECRET
        for method in ["post", "patch", "delete"]:
            with self.subTest(method=method):
                response = getattr(self.client, method)(
                    "/api/v1/_test/signed-in/", {}, format="json", HTTP_X_CSRFTOKEN=CSRF_SECRET
                )

                self.assertEqual(response.status_code, 204)

    def test_tc_g_04_read_without_csrf_token_is_allowed(self):
        """TC-G-04: GET does not need a CSRF token."""
        response = self.client.get("/api/v1/_test/signed-in/")

        self.assertEqual(response.status_code, 200)
