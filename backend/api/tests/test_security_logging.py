"""req_028 · OWASP A09 Security Logging and Alerting Failures."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from accounts.tests.factories import create_user, create_writer
from accounts.tests.google import CALLBACK_URL, fake_google_app, google_profile, google_sign_in, start_google_login
from chapters.tests.factories import create_chapter
from novels.tests.factories import create_novel, novel_payload


class SecurityLogTests(TestCase):
    def _log(self, action):
        with self.assertLogs("security", level="INFO") as captured:
            action()
        return "\n".join(captured.output)

    def test_tc_028_14_guest_401_is_logged(self):
        """TC-028-14: 401 → access_denied with status, code, method, path and IP."""
        output = self._log(lambda: APIClient().patch("/api/v1/me/", {}, format="json", HTTP_X_REAL_IP="203.0.113.9"))

        self.assertIn("access_denied", output)
        for part in ["status=401", "code=NOT_AUTHENTICATED", "method=PATCH", "path=/api/v1/me/",
                     "ip=203.0.113.9", "user_id=-"]:
            self.assertIn(part, output)

    def test_tc_028_14_403_is_logged_with_user_id_but_no_email(self):
        """TC-028-14: 403 → access_denied with the user id; the email is never logged."""
        reader = create_user(email="secret.reader@gmail.com")
        client = APIClient()
        client.force_login(reader)

        output = self._log(lambda: client.post("/api/v1/novels/", novel_payload(), format="json"))

        self.assertIn("status=403", output)
        self.assertIn("code=WRITER_ROLE_REQUIRED", output)
        self.assertIn(f"user_id={reader.id}", output)
        self.assertNotIn("secret.reader@gmail.com", output)

    def test_tc_028_14_role_switch_is_logged(self):
        user = create_user()
        client = APIClient()
        client.force_login(user)

        output = self._log(lambda: client.post("/api/v1/me/role/", {"role": "WRITER"}, format="json"))

        self.assertIn("role_switch", output)
        self.assertIn("old=READER new=WRITER", output)

    def test_tc_028_14_novel_delete_is_logged(self):
        writer = create_writer()
        novel = create_novel(writer)
        client = APIClient()
        client.force_login(writer)

        output = self._log(lambda: client.delete(f"/api/v1/novels/{novel.id}/"))

        self.assertIn(f"novel_deleted", output)
        self.assertIn(f"novel_id={novel.id}", output)

    def test_tc_028_14_chapter_delete_is_logged(self):
        writer = create_writer()
        chapter = create_chapter(create_novel(writer), 1)
        client = APIClient()
        client.force_login(writer)

        output = self._log(lambda: client.delete(f"/api/v1/chapters/{chapter.id}/"))

        self.assertIn("chapter_deleted", output)
        self.assertIn(f"chapter_id={chapter.id}", output)

    def test_tc_028_14_logout_is_logged(self):
        user = create_user()
        client = APIClient()
        client.force_login(user)

        output = self._log(lambda: client.post("/api/v1/auth/logout/"))

        self.assertIn("logout", output)
        self.assertIn(f"user_id={user.id}", output)

    @override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
    @patch.object(SimpleRateThrottle, "THROTTLE_RATES", {"anon": "1/min", "user": "5/min"})
    def test_tc_028_14_throttled_request_is_logged(self):
        cache.clear()
        client = APIClient()
        client.get("/api/v1/auth/csrf/")

        output = self._log(lambda: client.get("/api/v1/auth/csrf/"))

        self.assertIn("throttled", output)
        self.assertIn("status=429", output)


@fake_google_app
class SignInLogTests(TestCase):
    def test_tc_028_14_google_sign_in_is_logged_without_email(self):
        """TC-028-14: sign-in → login event with user id; no email in the log."""
        with self.assertLogs("security", level="INFO") as captured:
            google_sign_in(APIClient(), google_profile(email="new.person@gmail.com"))
        output = "\n".join(captured.output)

        self.assertIn("login ", output)
        self.assertNotIn("new.person@gmail.com", output)

    def test_tc_028_14_cancelled_sign_in_is_logged(self):
        client = APIClient()
        start = start_google_login(client, "/")
        state = start["Location"].split("state=")[1].split("&")[0]

        with self.assertLogs("security", level="WARNING") as captured:
            client.get(CALLBACK_URL, {"error": "access_denied", "state": state})

        self.assertIn("login_failed", "\n".join(captured.output))
        self.assertIn("reason=cancelled", "\n".join(captured.output))
