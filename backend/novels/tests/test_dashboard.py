"""req_017 — Writer dashboard: GET /me/novels/ (TC-017-02)."""

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.models import ChapterStatus, UploadBatch
from chapters.tests.factories import create_chapter
from novels.models import ModerationState
from novels.tests.factories import create_novel

URL = "/api/v1/me/novels/"


class MyNovelsTests(TestCase):
    def test_tc_017_02_writer_sees_own_novels_with_counts(self):
        """TC-017-02: own novels only (not deleted), each with draft_count and scheduled_count."""
        writer = create_writer()
        novel = create_novel(writer, title="Mine")
        create_novel(writer, title="Gone", state=ModerationState.DELETED)
        create_novel(create_writer(), title="Not mine")
        create_chapter(novel, 1)
        create_chapter(novel, 2, status=ChapterStatus.DRAFT)
        create_chapter(novel, 3, status=ChapterStatus.SCHEDULED)
        batch = UploadBatch.objects.create(novel=novel, created_by=writer)
        create_chapter(novel, 4, status=ChapterStatus.DRAFT, batch=batch)  # Mode 2 preview: not a saved draft
        client = APIClient()
        client.force_login(writer)

        response = client.get(URL)

        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual([n["title"] for n in results], ["Mine"])
        self.assertEqual((results[0]["draft_count"], results[0]["scheduled_count"]), (1, 1))
        self.assertIn("cover_url", results[0])

    def test_tc_017_02_reader_gets_403_and_guest_401(self):
        """TC-017-02: reader → 403 WRITER_ROLE_REQUIRED."""
        reader = APIClient()
        reader.force_login(create_user())

        response = reader.get(URL)

        self.assertEqual((response.status_code, response.json()["error"]["code"]), (403, "WRITER_ROLE_REQUIRED"))
        self.assertEqual(APIClient().get(URL).status_code, 401)
