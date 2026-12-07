"""req_028 · OWASP A07 Authentication Failures: session handling."""

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user
from accounts.tests.google import fake_google_app, finish_google_login, google_profile, start_google_login


@fake_google_app
class SessionFixationTests(TestCase):
    def test_tc_028_12_session_key_changes_on_sign_in(self):
        """TC-028-12: the session id used before sign-in is not the one after it (no fixation)."""
        client = APIClient()
        start = start_google_login(client, "/")
        before = client.cookies["sessionid"].value

        finish_google_login(client, start, google_profile())

        self.assertNotEqual(client.cookies["sessionid"].value, before)
        stolen = APIClient()
        stolen.cookies["sessionid"] = before
        self.assertEqual(stolen.get("/api/v1/me/").status_code, 401)


class SessionInvalidationTests(TestCase):
    def test_tc_028_12_old_session_is_rejected_after_logout(self):
        """TC-028-12: after logout the old session cookie no longer works."""
        client = APIClient()
        client.force_login(create_user())
        old_session = client.cookies["sessionid"].value

        client.post("/api/v1/auth/logout/")
        replay = APIClient()
        replay.cookies["sessionid"] = old_session

        self.assertEqual(replay.get("/api/v1/me/").status_code, 401)

    def test_tc_028_12_deactivated_user_loses_access(self):
        """TC-028-12: a signed-in user who is deactivated gets 401 on the next request."""
        user = create_user()
        client = APIClient()
        client.force_login(user)

        user.is_active = False
        user.save(update_fields=["is_active"])

        self.assertEqual(client.get("/api/v1/me/").status_code, 401)
