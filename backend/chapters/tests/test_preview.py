from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.models import Chapter

URL = "/api/v1/chapters/preview/"


class PreviewTests(TestCase):
    def test_tc_004_01_preview_returns_sanitised_html_and_saves_nothing(self):
        """TC-004-01: POST /chapters/preview/ → 200 with sanitised HTML; no chapter created."""
        client = APIClient()
        client.force_login(create_writer())

        response = client.post(
            URL, {"title": "Chapter 1", "content_html": "<p>Hello</p><script>x()</script>"}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"title": "Chapter 1", "content_html": "<p>Hello</p>"})
        self.assertEqual(Chapter.objects.count(), 0)

    def test_preview_requires_writer_role(self):
        client = APIClient()
        client.force_login(create_user())

        response = client.post(URL, {"title": "x", "content_html": "<p>x</p>"}, format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "WRITER_ROLE_REQUIRED")

    def test_preview_of_only_unsafe_html_is_rejected(self):
        client = APIClient()
        client.force_login(create_writer())

        response = client.post(URL, {"title": "x", "content_html": "<script>x()</script>"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("content_html", response.json()["error"]["details"])
