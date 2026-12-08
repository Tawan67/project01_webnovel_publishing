from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user


class DisplayNameTests(TestCase):
    """TC-031-04: PATCH /me/ display_name is plain text, 1–50 characters after trimming (req_031)."""

    def setUp(self):
        self.client = APIClient()
        self.user = create_user(display_name="Tawan")
        self.client.force_login(self.user)

    def patch(self, name):
        return self.client.patch("/api/v1/me/", {"display_name": name}, format="json")

    def test_tc_031_04_display_name_is_trimmed_and_saved(self):
        """TC-031-04: "  Ploy  " is saved as "Ploy"."""
        response = self.patch("  Ploy  ")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "Ploy")
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, "Ploy")

    def test_tc_031_04_empty_or_blank_display_name_returns_400(self):
        """TC-031-04: "" and "   " → 400 VALIDATION_ERROR with details.display_name; name unchanged."""
        for name in ["", "   "]:
            with self.subTest(name=name):
                response = self.patch(name)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("display_name", response.json()["error"]["details"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, "Tawan")

    def test_tc_031_04_display_name_over_50_chars_returns_400(self):
        """TC-031-04: 51 characters → 400 VALIDATION_ERROR."""
        response = self.patch("ก" * 51)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("display_name", response.json()["error"]["details"])

    def test_tc_031_04_display_name_of_50_chars_is_saved(self):
        """TC-031-04: exactly 50 characters → saved."""
        response = self.patch("ก" * 50)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "ก" * 50)

    def test_tc_031_04_html_in_display_name_is_kept_as_plain_text(self):
        """TC-031-04 / req_031: HTML-looking names are stored as typed (rendered as text by the SPA)."""
        response = self.patch("<b>Ploy</b>")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "<b>Ploy</b>")

    def test_tc_031_04_theme_only_patch_does_not_need_display_name(self):
        """PATCH /me/ fields stay optional: changing only the theme still works."""
        response = self.client.patch("/api/v1/me/", {"theme": "DARK"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "Tawan")
