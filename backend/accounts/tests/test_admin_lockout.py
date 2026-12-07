"""req_028 · OWASP A07: brute-force lockout for the Django admin password login."""

from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from accounts.lockout import MAX_FAILURES
from accounts.models import User

LOGIN_URL = "/admin/login/"
ATTACKER_IP = "203.0.113.66"


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class AdminLockoutTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_superuser("ops@example.com", "correct-horse-battery-staple")

    def _login(self, password, ip=ATTACKER_IP):
        return Client().post(
            LOGIN_URL, {"username": "ops@example.com", "password": password, "next": "/admin/"},
            HTTP_X_REAL_IP=ip,
        )

    def test_tc_028_17_ip_is_locked_after_repeated_failures(self):
        """TC-028-17: after 5 wrong passwords the IP gets 429, even with the right password."""
        failures = [self._login("wrong").status_code for _ in range(MAX_FAILURES)]

        locked = self._login("correct-horse-battery-staple")

        self.assertEqual(failures, [200] * MAX_FAILURES)  # form re-shown with an error
        self.assertEqual(locked.status_code, 429)

    def test_tc_028_17_other_ip_is_not_locked(self):
        """TC-028-17: the lockout is per IP; another IP can still sign in."""
        for _ in range(MAX_FAILURES):
            self._login("wrong")

        response = self._login("correct-horse-battery-staple", ip="198.51.100.20")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/")

    def test_tc_028_17_successful_login_resets_the_counter(self):
        for _ in range(MAX_FAILURES - 1):
            self._login("wrong")
        self._login("correct-horse-battery-staple")

        response = self._login("wrong")

        self.assertEqual(response.status_code, 200)  # counter restarted, not locked

    def test_tc_028_17_lockout_is_logged(self):
        for _ in range(MAX_FAILURES):
            self._login("wrong")

        with self.assertLogs("security", level="WARNING") as captured:
            self._login("anything")

        output = "\n".join(captured.output)
        self.assertIn("admin_login_locked", output)
        self.assertIn(f"ip={ATTACKER_IP}", output)
        self.assertNotIn("ops@example.com", output)
