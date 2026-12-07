from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Role
from accounts.tests.factories import create_user

ROLE_URL = "/api/v1/me/role/"


class RoleSwitchTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.client = APIClient()
        self.client.force_login(self.user)

    def test_tc_003_01_switch_to_writer_and_back(self):
        """TC-003-01: POST /me/role/ WRITER then READER changes active_role each time."""
        to_writer = self.client.post(ROLE_URL, {"role": "WRITER"}, format="json")
        self.user.refresh_from_db()
        self.assertEqual(to_writer.status_code, 200)
        self.assertEqual(to_writer.json()["active_role"], "WRITER")
        self.assertEqual(self.user.active_role, Role.WRITER)

        to_reader = self.client.post(ROLE_URL, {"role": "READER"}, format="json")
        self.user.refresh_from_db()
        self.assertEqual(to_reader.json()["active_role"], "READER")
        self.assertEqual(self.user.active_role, Role.READER)

    def test_tc_003_02_admin_is_not_selectable(self):
        """TC-003-02: role ADMIN → 400 VALIDATION_ERROR; is_admin unchanged."""
        response = self.client.post(ROLE_URL, {"role": "ADMIN"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("role", response.json()["error"]["details"])
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_admin)
        self.assertEqual(self.user.active_role, Role.READER)

    def test_tc_003_03_guest_gets_401(self):
        """TC-003-03: guest POST /me/role/ → 401."""
        response = APIClient().post(ROLE_URL, {"role": "WRITER"}, format="json")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")

    def test_role_switch_requires_csrf_token(self):
        """POST /me/role/ follows TC-G-04."""
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.post(ROLE_URL, {"role": "WRITER"}, format="json")

        self.assertEqual(response.status_code, 403)
