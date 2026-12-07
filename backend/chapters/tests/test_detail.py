from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel


def detail(client, chapter):
    return client.get(f"/api/v1/chapters/{chapter.id}/")


class ChapterReaderTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner, title="Dark Magic Academy")

    def test_tc_001_02_guest_reads_published_chapter(self):
        """TC-001-02: guest GET /chapters/{id}/ for a published chapter → 200 with content_html."""
        chapter = create_chapter(self.novel, 1, content_html="<p>Once upon a time</p>")

        response = detail(APIClient(), chapter)

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["content_html"], "<p>Once upon a time</p>")
        self.assertEqual(body["novel"], {"id": self.novel.id, "title": "Dark Magic Academy", "rating": "GENERAL"})
        self.assertFalse(body["is_owner"])

    def test_tc_006_01_previous_and_next_at_start_middle_end(self):
        """TC-006-01: first → previous null; middle → both; last → next null."""
        first, middle, last = (create_chapter(self.novel, n) for n in (1, 2, 3))

        nav = {c.position: detail(APIClient(), c).json() for c in (first, middle, last)}

        self.assertIsNone(nav[1]["previous"])
        self.assertEqual(nav[1]["next"], {"id": middle.id, "title": middle.title})
        self.assertEqual(nav[2]["previous"]["id"], first.id)
        self.assertEqual(nav[2]["next"]["id"], last.id)
        self.assertEqual(nav[3]["previous"]["id"], middle.id)
        self.assertIsNone(nav[3]["next"])

    def test_tc_006_02_navigation_skips_hidden_chapters(self):
        """TC-006-02: previous / next skip DRAFT, SCHEDULED, banned and deleted chapters."""
        first = create_chapter(self.novel, 1)
        create_chapter(self.novel, 2, status=ChapterStatus.DRAFT)
        create_chapter(self.novel, 3, status=ChapterStatus.SCHEDULED)
        create_chapter(self.novel, 4, state=ModerationState.BANNED)
        create_chapter(self.novel, 5, state=ModerationState.DELETED)
        last = create_chapter(self.novel, 6)

        self.assertEqual(detail(APIClient(), first).json()["next"]["id"], last.id)
        self.assertEqual(detail(APIClient(), last).json()["previous"]["id"], first.id)

    def test_tc_006_03_unpublished_chapter_visible_only_to_owner(self):
        """TC-006-03: DRAFT / SCHEDULED → guest 404, other writer 404, owner 200."""
        owner = APIClient()
        owner.force_login(self.owner)
        stranger = APIClient()
        stranger.force_login(create_writer())
        for status in [ChapterStatus.DRAFT, ChapterStatus.SCHEDULED]:
            with self.subTest(status=status):
                chapter = create_chapter(self.novel, 10 if status == ChapterStatus.DRAFT else 11, status=status)

                self.assertEqual(detail(APIClient(), chapter).status_code, 404)
                self.assertEqual(detail(stranger, chapter).status_code, 404)
                owner_view = detail(owner, chapter)
                self.assertEqual(owner_view.status_code, 200)
                self.assertTrue(owner_view.json()["is_owner"])

    def test_tc_006_04_chapter_of_hidden_novel_is_404(self):
        """TC-006-04: chapters of a banned or deleted novel → 404."""
        for state in [ModerationState.BANNED, ModerationState.DELETED]:
            with self.subTest(state=state):
                novel = create_novel(self.owner, state=state)
                chapter = create_chapter(novel, 1)

                response = detail(APIClient(), chapter)

                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_banned_or_deleted_chapter_is_404(self):
        for n, state in enumerate([ModerationState.BANNED, ModerationState.DELETED], start=20):
            with self.subTest(state=state):
                self.assertEqual(detail(APIClient(), create_chapter(self.novel, n, state=state)).status_code, 404)
