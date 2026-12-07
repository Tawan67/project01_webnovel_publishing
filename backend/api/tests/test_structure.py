from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import URLResolver, get_resolver
from rest_framework.test import APIClient

# Routes allowed outside /api/v1/. Add the allauth callback prefix here in req_002.
NON_API_PREFIXES = ("admin/",)


def _all_routes(patterns, prefix=""):
    for pattern in patterns:
        route = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            yield from _all_routes(pattern.url_patterns, route)
        else:
            yield route


class UrlStructureTests(SimpleTestCase):
    def test_tc_014_01_every_api_route_is_under_api_v1(self):
        """TC-014-01: every API route starts with /api/v1/ (except Django admin)."""
        routes = list(_all_routes(get_resolver().url_patterns))

        self.assertIn("api/v1/health/", routes)
        outside = [r for r in routes if not r.startswith(("api/v1/",) + NON_API_PREFIXES)]
        self.assertEqual(outside, [])

    def test_tc_014_04_installed_apps_has_one_app_per_domain(self):
        """TC-014-04: INSTALLED_APPS contains the six domain apps."""
        for app in ["accounts", "novels", "chapters", "social", "moderation", "stats"]:
            with self.subTest(app=app):
                self.assertIn(app, settings.INSTALLED_APPS)


class HealthTests(TestCase):
    def test_health_returns_ok_for_guests(self):
        response = APIClient().get("/api/v1/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_old_unversioned_health_path_is_gone(self):
        response = APIClient().get("/api/health/")

        self.assertEqual(response.status_code, 404)
