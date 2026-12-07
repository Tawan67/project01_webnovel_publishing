from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.tests.factories import create_user


@override_settings(ROOT_URLCONF="api.tests.urls")
class PaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for _ in range(60):
            create_user()

    def setUp(self):
        self.client = APIClient()

    def test_tc_014_03_list_response_has_standard_shape(self):
        """TC-014-03: list → {count, next, previous, results}, 20 per page by default."""
        response = self.client.get("/api/v1/_test/users/")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), {"count", "next", "previous", "results"})
        self.assertEqual(body["count"], 60)
        self.assertEqual(len(body["results"]), 20)
        self.assertIsNone(body["previous"])

    def test_tc_014_03_page_links_are_relative_paths(self):
        """TC-014-03: next / previous are relative, e.g. /api/v1/novels/?page=2."""
        response = self.client.get("/api/v1/_test/users/?page=2")

        body = response.json()
        self.assertEqual(body["next"], "/api/v1/_test/users/?page=3")
        self.assertEqual(body["previous"], "/api/v1/_test/users/")

    def test_tc_014_03_page_size_is_capped_at_50(self):
        """TC-014-03: page_size above 50 returns 50 items."""
        response = self.client.get("/api/v1/_test/users/?page_size=100")

        self.assertEqual(len(response.json()["results"]), 50)

    def test_tc_014_03_page_size_below_cap_is_respected(self):
        """TC-014-03: page_size up to 50 is used as given."""
        response = self.client.get("/api/v1/_test/users/?page_size=5")

        self.assertEqual(len(response.json()["results"]), 5)
