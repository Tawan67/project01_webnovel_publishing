"""req_028 · OWASP A02 Security Misconfiguration, A07 cookies, A10 exceptional conditions."""

import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import Client, TestCase, override_settings
from rest_framework.test import APIClient

from accounts.tests.google import fake_google_app, google_profile, google_sign_in

BACKEND_DIR = Path(settings.BASE_DIR)
EXPECTED_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class SecurityHeaderTests(TestCase):
    def test_tc_028_04_security_headers_on_api_responses(self):
        """TC-028-04: success, error and 404 responses all carry the security headers."""
        client = APIClient()
        for label, response in [
            ("200", client.get("/api/v1/health/")),
            ("401", client.get("/api/v1/me/")),
            ("404", client.get("/api/v1/does-not-exist/")),
        ]:
            for header, value in EXPECTED_HEADERS.items():
                with self.subTest(response=label, header=header):
                    self.assertEqual(response.headers.get(header), value)


class NoDebugOutputTests(TestCase):
    def test_tc_028_05_unknown_api_url_returns_json_404(self):
        """TC-028-05: unknown /api/ URL → JSON 404 NOT_FOUND, not an HTML / debug page."""
        response = APIClient().get("/api/v1/does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_tc_028_05_browsable_api_is_not_served(self):
        """TC-028-05: Accept: text/html still gets JSON, never DRF's HTML browsable API."""
        response = APIClient().get("/api/v1/health/", HTTP_ACCEPT="text/html")

        self.assertTrue(response["Content-Type"].startswith("application/json"))
        self.assertNotIn("<html", response.content.decode().lower())

    def test_tc_028_06_refuses_to_start_without_secret_key(self):
        """TC-028-06: DJANGO_DEBUG=0 and no DJANGO_SECRET_KEY → ImproperlyConfigured at startup."""
        env = {k: v for k, v in os.environ.items() if k != "DJANGO_SECRET_KEY"}
        env["DJANGO_DEBUG"] = "0"

        result = subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=60,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_tc_028_06_refuses_wildcard_allowed_hosts(self):
        """TC-028-06: DJANGO_ALLOWED_HOSTS=* with DEBUG off → ImproperlyConfigured."""
        env = dict(os.environ, DJANGO_DEBUG="0", DJANGO_SECRET_KEY="x" * 50, DJANGO_ALLOWED_HOSTS="*")

        result = subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=60,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_ALLOWED_HOSTS", result.stderr)


@fake_google_app
class CookieFlagTests(TestCase):
    def test_tc_028_13_session_cookie_is_httponly_and_lax(self):
        """TC-028-13: sessionid after sign-in is HttpOnly and SameSite=Lax."""
        client = APIClient()

        response = google_sign_in(client, google_profile())

        cookie = response.cookies["sessionid"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")

    def test_tc_028_13_csrf_cookie_is_lax_and_readable_by_js(self):
        """TC-028-13: csrftoken is SameSite=Lax and not HttpOnly (the SPA reads it)."""
        response = APIClient().get("/api/v1/auth/csrf/")

        cookie = response.cookies["csrftoken"]
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertFalse(cookie["httponly"])


@override_settings(ROOT_URLCONF="api.tests.urls")
class UnexpectedErrorTests(TestCase):
    def test_tc_028_15_unexpected_error_returns_generic_500(self):
        """TC-028-15: an unexpected exception → 500 INTERNAL_ERROR without internal details."""
        client = Client(raise_request_exception=False)

        response = client.get("/api/v1/_test/crash/")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {"error": {
            "code": "INTERNAL_ERROR", "message": "Something went wrong. Please try again later.", "details": {},
        }})
        body = response.content.decode()
        self.assertNotIn("hunter2", body)
        self.assertNotIn("Traceback", body)


class CacheBackendTests(TestCase):
    def _cache_backend(self, **env):
        full_env = {k: v for k, v in os.environ.items() if k != "REDIS_URL"}
        full_env.update(DJANGO_DEBUG="0", DJANGO_SECRET_KEY="x" * 50, **env)
        result = subprocess.run(
            [sys.executable, "-c", "import config.settings as s; print(s.CACHES['default']['BACKEND'])"],
            cwd=BACKEND_DIR, env=full_env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def test_tc_028_19_redis_cache_when_redis_url_is_set(self):
        """TC-028-19: REDIS_URL set → shared Redis cache (rate limits hold across processes)."""
        self.assertEqual(
            self._cache_backend(REDIS_URL="redis://redis:6379/0"), "django.core.cache.backends.redis.RedisCache"
        )

    def test_tc_028_19_local_memory_cache_without_redis_url(self):
        """TC-028-19: no REDIS_URL → per-process memory cache."""
        self.assertEqual(self._cache_backend(), "django.core.cache.backends.locmem.LocMemCache")


class AnonThrottleRateTests(TestCase):
    """TC-028-22: test stacks can raise the guest limit with DJANGO_THROTTLE_ANON; bad values stop startup."""

    def _settings(self, **env):
        full_env = {k: v for k, v in os.environ.items() if k != "DJANGO_THROTTLE_ANON"}
        full_env.update(DJANGO_DEBUG="0", DJANGO_SECRET_KEY="x" * 50, **env)
        return subprocess.run(
            [sys.executable, "-c",
             "import config.settings as s; print(s.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']['anon'])"],
            cwd=BACKEND_DIR, env=full_env, capture_output=True, text=True, timeout=60,
        )

    def test_tc_028_22_default_guest_rate(self):
        result = self._settings()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "120/min")

    def test_tc_028_22_guest_rate_from_env(self):
        result = self._settings(DJANGO_THROTTLE_ANON="1000/min")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1000/min")

    def test_tc_028_22_invalid_guest_rate_refuses_to_start(self):
        for value in ("abc", "0/min", "100/week", "100"):
            with self.subTest(value=value):
                result = self._settings(DJANGO_THROTTLE_ANON=value)

                self.assertNotEqual(result.returncode, 0)
                self.assertIn("DJANGO_THROTTLE_ANON", result.stderr)
