from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from chapters.models import ChapterStatus
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel


class NovelChapterListTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        create_chapter(self.novel, 3)
        create_chapter(self.novel, 1)
        create_chapter(self.novel, 2, status=ChapterStatus.DRAFT)
        create_chapter(self.novel, 4, status=ChapterStatus.SCHEDULED)
        create_chapter(self.novel, 5, state=ModerationState.BANNED)
        self.url = f"/api/v1/novels/{self.novel.id}/chapters/"

    def test_tc_007_02_guest_sees_only_published_chapters_in_order(self):
        """TC-007-02: guest GET /novels/{id}/chapters/ → only PUBLISHED chapters, ordered by position."""
        response = APIClient().get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([c["position"] for c in response.json()], [1, 3])
        self.assertEqual(
            set(response.json()[0]), {"id", "position", "title", "status", "publish_at", "published_at", "is_read"}
        )

    def test_owner_include_all_adds_drafts_and_scheduled(self):
        client = APIClient()
        client.force_login(self.owner)

        response = client.get(self.url, {"include": "all"})

        self.assertEqual([c["position"] for c in response.json()], [1, 2, 3, 4])

    def test_include_all_is_ignored_for_non_owner(self):
        client = APIClient()
        client.force_login(create_writer())

        response = client.get(self.url, {"include": "all"})

        self.assertEqual([c["position"] for c in response.json()], [1, 3])

    def test_unknown_novel_returns_404(self):
        self.assertEqual(APIClient().get("/api/v1/novels/999999/chapters/").status_code, 404)
