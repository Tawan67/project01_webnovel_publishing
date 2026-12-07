from datetime import UTC, datetime
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from chapters.models import Chapter, ChapterStatus
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel

NOW = datetime(2026, 12, 7, 13, 0, tzinfo=UTC)


def chapters_url(novel):
    return f"/api/v1/novels/{novel.id}/chapters/"


class CreateChapterTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        self.client = APIClient()
        self.client.force_login(self.owner)

    @patch("django.utils.timezone.now", return_value=NOW)
    def test_tc_004_03_publish_now_appends_chapter(self, _now):
        """TC-004-03: schedule NOW → 201, PUBLISHED, published_at set, position = last + 1."""
        create_chapter(self.novel, 1)
        create_chapter(self.novel, 2)

        response = self.client.post(
            chapters_url(self.novel),
            {"title": "Chapter 3", "content_html": "<p>Three</p>", "schedule": {"mode": "NOW"}},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "PUBLISHED")
        self.assertEqual(body["published_at"], "2026-12-07T13:00:00Z")
        self.assertEqual(body["position"], 3)
        self.novel.refresh_from_db()
        self.assertEqual(self.novel.last_published_at, NOW)

    def test_tc_004_03_position_skips_deleted_chapters(self):
        """Positions are never reused, even when the last chapter was deleted."""
        create_chapter(self.novel, 1)
        create_chapter(self.novel, 2, state=ModerationState.DELETED)

        response = self.client.post(chapters_url(self.novel), {"title": "Next", "content_html": "<p>x</p>"},
                                    format="json")

        self.assertEqual(response.json()["position"], 3)

    def test_tc_004_04_title_and_content_are_required(self):
        """TC-004-04: missing title or content_html → 400 VALIDATION_ERROR."""
        for body, field in [({"content_html": "<p>x</p>"}, "title"), ({"title": "x"}, "content_html")]:
            with self.subTest(missing=field):
                response = self.client.post(chapters_url(self.novel), body, format="json")

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn(field, response.json()["error"]["details"])
        self.assertEqual(Chapter.objects.count(), 0)

    def test_content_is_sanitised_before_saving(self):
        response = self.client.post(
            chapters_url(self.novel), {"title": "x", "content_html": '<p onclick="x()">ok</p><script>bad()</script>'},
            format="json",
        )

        self.assertEqual(response.json()["content_html"], "<p>ok</p>")
        self.assertEqual(Chapter.objects.get().content_html, "<p>ok</p>")

    def test_schedule_and_draft_modes_are_not_available_in_phase_1(self):
        """SCHEDULE (req_022) and DRAFT (req_023) arrive in Phase 5 → 400 for now."""
        for mode in ["SCHEDULE", "DRAFT"]:
            with self.subTest(mode=mode):
                response = self.client.post(
                    chapters_url(self.novel),
                    {"title": "x", "content_html": "<p>x</p>", "schedule": {"mode": mode}}, format="json",
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("schedule", response.json()["error"]["details"])

    def test_cannot_add_chapter_to_deleted_novel(self):
        novel = create_novel(self.owner, state=ModerationState.DELETED)

        response = self.client.post(chapters_url(novel), {"title": "x", "content_html": "<p>x</p>"}, format="json")

        self.assertEqual(response.status_code, 404)


class ChapterOwnershipTests(TestCase):
    def test_tc_003_06_writer_adds_chapter_only_to_own_novel(self):
        """TC-003-06: own novel → 201; another writer's novel → 403 NOT_OWNER."""
        writer = create_writer()
        own = create_novel(writer)
        others = create_novel(create_writer())
        client = APIClient()
        client.force_login(writer)
        body = {"title": "x", "content_html": "<p>x</p>"}

        own_response = client.post(chapters_url(own), body, format="json")
        other_response = client.post(chapters_url(others), body, format="json")

        self.assertEqual(own_response.status_code, 201)
        self.assertEqual(other_response.status_code, 403)
        self.assertEqual(other_response.json()["error"]["code"], "NOT_OWNER")
        self.assertEqual(others.chapters.count(), 0)
