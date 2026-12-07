from django.test import TestCase, override_settings
from rest_framework.test import APIClient


@override_settings(ROOT_URLCONF="api.tests.urls")
class ErrorShapeTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_tc_014_02_error_responses_use_standard_shape(self):
        """TC-014-02: 400, 401, 403, 404 and 409 all return {"error": {code, message, details}}."""
        cases = [
            ("post", "/api/v1/_test/validation/", 400, "VALIDATION_ERROR"),
            ("get", "/api/v1/_test/signed-in/", 401, "NOT_AUTHENTICATED"),
            ("get", "/api/v1/_test/forbidden/", 403, "PERMISSION_DENIED"),
            ("get", "/api/v1/_test/missing/", 404, "NOT_FOUND"),
            ("get", "/api/v1/_test/conflict/", 409, "TAG_COOLDOWN"),
        ]
        for method, url, expected_status, expected_code in cases:
            with self.subTest(status=expected_status):
                response = getattr(self.client, method)(url, {}, format="json")

                self.assertEqual(response.status_code, expected_status)
                body = response.json()
                self.assertEqual(set(body), {"error"})
                self.assertEqual(set(body["error"]), {"code", "message", "details"})
                self.assertEqual(body["error"]["code"], expected_code)
                self.assertIsInstance(body["error"]["message"], str)
                self.assertIsInstance(body["error"]["details"], dict)

    def test_tc_014_02_validation_error_details_map_field_to_messages(self):
        """TC-014-02: VALIDATION_ERROR details maps each field to a list of messages."""
        response = self.client.post("/api/v1/_test/validation/", {}, format="json")

        details = response.json()["error"]["details"]
        self.assertEqual(list(details), ["title"])
        self.assertIsInstance(details["title"], list)

    def test_tc_014_02_conflict_error_keeps_its_details(self):
        """TC-014-02: a 409 error carries its details object."""
        response = self.client.get("/api/v1/_test/conflict/")

        self.assertEqual(
            response.json()["error"]["details"],
            {"next_tag_change_at": "2026-12-14T09:00:00Z"},
        )

    def test_tc_014_02_unknown_api_object_returns_not_found_shape(self):
        """TC-014-02: a missing object through a real lookup gives 404 NOT_FOUND."""
        response = self.client.get("/api/v1/_test/users/999999/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")
