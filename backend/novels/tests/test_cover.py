"""req_011 — Novel cover image (TC-011-01 … 05, 07)."""

import os

from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from api.tests.files import image_file, oversized_file, temp_media_root
from chapters.tests.factories import create_chapter
from novels.models import PLACEHOLDER_COVER_URL, Novel
from novels.tests.factories import create_novel

MEDIA = temp_media_root()


@override_settings(MEDIA_ROOT=MEDIA.name)
class CoverTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        MEDIA.cleanup()

    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        self.client = APIClient()
        self.client.force_login(self.owner)
        self.url = f"/api/v1/novels/{self.novel.id}/cover/"

    def _upload(self, file):
        return self.client.put(self.url, {"file": file}, format="multipart")

    def test_tc_011_01_owner_uploads_cover_stored_as_2_3_webp(self):
        """TC-011-01: 200 cover_url; the stored image is cropped to 2:3."""
        response = self._upload(image_file("wide.png", fmt="PNG", size=(1200, 600)))

        self.assertEqual(response.status_code, 200)
        self.novel.refresh_from_db()
        self.assertEqual(response.json()["cover_url"], self.novel.cover.url)
        self.assertTrue(response.json()["cover_url"].startswith("/media/covers/"))
        with Image.open(self.novel.cover.path) as stored:
            self.assertEqual(stored.format, "WEBP")
            self.assertAlmostEqual(stored.width / stored.height, 2 / 3, places=2)

    def test_tc_011_01_large_cover_is_scaled_to_600_wide(self):
        self._upload(image_file("big.jpg", size=(1800, 2700)))

        self.novel.refresh_from_db()
        with Image.open(self.novel.cover.path) as stored:
            self.assertEqual(stored.size, (600, 900))

    def test_tc_011_02_cover_over_2_mb_returns_413(self):
        """TC-011-02: > 2 MB → 413 FILE_TOO_LARGE."""
        response = self._upload(oversized_file("huge.jpg", 2 * 1024 * 1024 + 1))

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["error"]["code"], "FILE_TOO_LARGE")
        self.novel.refresh_from_db()
        self.assertFalse(self.novel.cover)

    def test_tc_011_02_wrong_type_returns_415(self):
        """TC-011-02: GIF / not an image → 415 UNSUPPORTED_FILE_TYPE."""
        for file in [image_file("anim.gif", fmt="GIF"), oversized_file("fake.jpg", 100)]:
            with self.subTest(file=file.name):
                response = self._upload(file)

                self.assertEqual(response.status_code, 415)
                self.assertEqual(response.json()["error"]["code"], "UNSUPPORTED_FILE_TYPE")

    def test_tc_011_02_missing_file_returns_415(self):
        response = self.client.put(self.url, {}, format="multipart")

        self.assertEqual(response.status_code, 415)

    def test_tc_011_03_novel_without_cover_shows_placeholder(self):
        """TC-011-03: cover_url = placeholder in NovelDetail and in NovelCard (Home)."""
        create_chapter(self.novel, 1)  # Home lists novels with a published chapter
        Novel.objects.filter(pk=self.novel.pk).update(last_published_at=timezone.now())

        detail = APIClient().get(f"/api/v1/novels/{self.novel.id}/").json()
        home = APIClient().get("/api/v1/home/").json()

        self.assertEqual(detail["cover_url"], PLACEHOLDER_COVER_URL)
        self.assertEqual([card["cover_url"] for card in home["recently_updated"]], [PLACEHOLDER_COVER_URL])

    def test_tc_011_03_uploaded_cover_shown_in_novel_detail(self):
        cover_url = self._upload(image_file()).json()["cover_url"]

        response = APIClient().get(f"/api/v1/novels/{self.novel.id}/")

        self.assertEqual(response.json()["cover_url"], cover_url)

    def test_tc_011_04_delete_cover_returns_placeholder(self):
        """TC-011-04: DELETE → cover_url = placeholder."""
        self._upload(image_file())

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"cover_url": PLACEHOLDER_COVER_URL})
        self.assertFalse(Novel.objects.get(pk=self.novel.pk).cover)

    def test_tc_011_05_non_owner_cannot_upload_cover(self):
        """TC-011-05: another writer → 403 NOT_OWNER; nothing stored."""
        other = APIClient()
        other.force_login(create_writer())

        response = other.put(self.url, {"file": image_file()}, format="multipart")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.novel.refresh_from_db()
        self.assertFalse(self.novel.cover)

    def test_tc_011_07_new_cover_gets_new_url(self):
        """TC-011-07: replacing a cover gives a new file name (no stale browser cache)."""
        first = self._upload(image_file()).json()["cover_url"]

        second = self._upload(image_file()).json()["cover_url"]

        self.assertNotEqual(first, second)
        self.assertTrue(os.path.exists(Novel.objects.get(pk=self.novel.pk).cover.path))
