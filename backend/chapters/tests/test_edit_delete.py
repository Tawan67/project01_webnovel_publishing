from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from chapters.models import Chapter
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel


def url(chapter):
    return f"/api/v1/chapters/{chapter.id}/"


class EditDeleteChapterTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        self.chapter = create_chapter(self.novel, 1, title="Old", content_html="<p>old</p>")

    def _client(self, user):
        client = APIClient()
        client.force_login(user)
        return client

    def test_tc_009_05_owner_edits_and_deletes_chapter(self):
        """TC-009-05: owner PATCH → 200; owner DELETE → 204 (soft delete)."""
        client = self._client(self.owner)

        patched = client.patch(url(self.chapter), {"title": "New", "content_html": "<p>new</p><script>x</script>"},
                               format="json")
        deleted = client.delete(url(self.chapter))

        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["title"], "New")
        self.assertEqual(patched.json()["content_html"], "<p>new</p>")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(Chapter.objects.get(pk=self.chapter.pk).state, ModerationState.DELETED)
        self.assertEqual(APIClient().get(url(self.chapter)).status_code, 404)

    def test_tc_009_05_non_owner_cannot_edit_or_delete_chapter(self):
        """TC-009-05: non-owner PATCH / DELETE → 403 NOT_OWNER; chapter unchanged."""
        client = self._client(create_writer())

        for method, body in [("patch", {"title": "Hacked"}), ("delete", None)]:
            with self.subTest(method=method):
                response = getattr(client, method)(url(self.chapter), body, format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.chapter.refresh_from_db()
        self.assertEqual((self.chapter.title, self.chapter.state), ("Old", ModerationState.ACTIVE))

    def test_tc_009_04_deleting_novel_hides_all_its_chapters(self):
        """TC-009-04 (chapter part): after the novel is deleted its chapters → 404 for others."""
        second = create_chapter(self.novel, 2)
        self._client(self.owner).delete(f"/api/v1/novels/{self.novel.id}/")

        for chapter in [self.chapter, second]:
            with self.subTest(chapter=chapter.position):
                self.assertEqual(APIClient().get(url(chapter)).status_code, 404)
        self.assertEqual(Chapter.objects.filter(novel=self.novel).count(), 2)  # rows kept

    def test_schedule_on_published_chapter_is_rejected(self):
        response = self._client(self.owner).patch(url(self.chapter), {"schedule": {"mode": "NOW"}}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("schedule", response.json()["error"]["details"])
