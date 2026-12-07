"""req_028 · OWASP A06 Insecure Design: rate limits and input size limits."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from accounts.tests.factories import create_user, create_writer
from novels.models import Novel
from novels.tests.factories import create_novel, novel_payload

TEST_RATES = {"anon": "3/min", "user": "5/min"}


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
@patch.object(SimpleRateThrottle, "THROTTLE_RATES", TEST_RATES)
class RateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = f"/api/v1/novels/{create_novel(create_writer()).id}/"

    def _get(self, client, ip="203.0.113.10"):
        return client.get(self.url, HTTP_X_REAL_IP=ip)

    def test_tc_028_10_guest_over_limit_gets_429(self):
        """TC-028-10: guest over the per-minute limit → 429 THROTTLED with retry_after."""
        client = APIClient()
        statuses = [self._get(client).status_code for _ in range(3)]

        response = self._get(client)

        self.assertEqual(statuses, [200, 200, 200])
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"]["code"], "THROTTLED")
        self.assertGreater(response.json()["error"]["details"]["retry_after"], 0)
        self.assertIn("Retry-After", response.headers)

    def test_tc_028_10_limit_is_per_client_ip(self):
        """TC-028-10: another IP (X-Real-IP from nginx) has its own counter."""
        client = APIClient()
        for _ in range(4):
            self._get(client, ip="203.0.113.10")

        self.assertEqual(self._get(client, ip="198.51.100.7").status_code, 200)

    def test_tc_028_10_signed_in_user_has_own_limit(self):
        """TC-028-10: a signed-in user is counted per user, not per IP."""
        for _ in range(4):
            self._get(APIClient())
        client = APIClient()
        client.force_login(create_user())

        statuses = [self._get(client).status_code for _ in range(6)]

        self.assertEqual(statuses, [200] * 5 + [429])

    def test_tc_028_10_health_is_never_limited(self):
        """TC-028-10: /health/ is not rate limited (CI / monitoring polls it)."""
        client = APIClient()

        statuses = {client.get("/api/v1/health/", HTTP_X_REAL_IP="203.0.113.10").status_code for _ in range(10)}

        self.assertEqual(statuses, {200})


class InputSizeLimitTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_login(create_writer())

    def test_tc_028_11_synopsis_over_5000_chars_is_rejected(self):
        """TC-028-11: synopsis > 5000 characters → 400 VALIDATION_ERROR."""
        ok = self.client.post("/api/v1/novels/", novel_payload(synopsis="a" * 5000), format="json")
        too_long = self.client.post("/api/v1/novels/", novel_payload(synopsis="a" * 5001), format="json")

        self.assertEqual(ok.status_code, 201)
        self.assertEqual(too_long.status_code, 400)
        self.assertIn("synopsis", too_long.json()["error"]["details"])

    def test_tc_028_11_chapter_size_limits(self):
        """TC-028-11: chapter title > 300 or content_html > 200 000 characters → 400 VALIDATION_ERROR."""
        novel = Novel.objects.get(pk=self.client.post("/api/v1/novels/", novel_payload(), format="json").json()["id"])
        url = f"/api/v1/novels/{novel.id}/chapters/"
        ok_content = "<p>" + "a" * (200_000 - 7) + "</p>"

        ok = self.client.post(url, {"title": "t" * 300, "content_html": ok_content}, format="json")
        long_title = self.client.post(url, {"title": "t" * 301, "content_html": "<p>x</p>"}, format="json")
        long_content = self.client.post(url, {"title": "x", "content_html": ok_content + "a"}, format="json")

        self.assertEqual(ok.status_code, 201)
        self.assertIn("title", long_title.json()["error"]["details"])
        self.assertIn("content_html", long_content.json()["error"]["details"])

    def test_tc_028_11_more_than_10_related_links_is_rejected(self):
        """TC-028-11: more than 10 related links → 400 VALIDATION_ERROR."""
        links = [{"label": f"L{i}", "url": f"https://example.com/{i}"} for i in range(11)]

        response = self.client.post("/api/v1/novels/", novel_payload(related_links=links), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("related_links", response.json()["error"]["details"])
