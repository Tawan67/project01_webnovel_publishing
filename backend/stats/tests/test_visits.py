from datetime import UTC, date, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user
from stats.models import SiteVisit

ANON = "0123456789abcdef0123456789abcdef"
URL = "/api/v1/stats/visit/"


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


class SiteVisitTests(TestCase):
    def test_tc_019_01_one_visit_per_visitor_per_day(self):
        """TC-019-01: POST /stats/visit/ twice on the same day, once the next day → 2 SiteVisit rows."""
        client = APIClient()
        client.cookies["anon_id"] = ANON
        day = datetime(2026, 12, 2, 3, 0, tzinfo=UTC)

        with at(day):
            first = client.post(URL)
        with at(day + timedelta(hours=5)):
            client.post(URL)
        with at(day + timedelta(days=1)):
            client.post(URL)

        self.assertEqual(first.status_code, 204)
        self.assertEqual(SiteVisit.objects.filter(anonymous_id=ANON).count(), 2)

    def test_tc_019_03_day_boundary_is_utc_plus_7(self):
        """TC-019-03: a visit at 2026-12-01T23:30:00Z is counted on 2 Dec."""
        client = APIClient()
        client.cookies["anon_id"] = ANON

        with at(datetime(2026, 12, 1, 23, 30, tzinfo=UTC)):
            client.post(URL)

        self.assertEqual(SiteVisit.objects.get().visit_date, date(2026, 12, 2))

    def test_new_guest_gets_anon_id_and_signed_in_user_is_linked(self):
        guest = APIClient().post(URL)
        user = create_user()
        client = APIClient()
        client.force_login(user)
        client.post(URL)

        self.assertEqual(guest.status_code, 204)
        self.assertIn("anon_id", guest.cookies)
        self.assertEqual(SiteVisit.objects.filter(user=user).count(), 1)
