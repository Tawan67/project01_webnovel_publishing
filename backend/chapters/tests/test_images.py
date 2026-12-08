"""req_010 — Images inside chapters: POST /images/ (TC-010-01 … 04, 06)."""

from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from api.tests.files import image_file, oversized_file, temp_media_root
from chapters.models import ChapterImage

MEDIA = temp_media_root()
URL = "/api/v1/images/"


@override_settings(MEDIA_ROOT=MEDIA.name)
class ChapterImageUploadTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        MEDIA.cleanup()

    def setUp(self):
        self.client = APIClient()
        self.client.force_login(create_writer())

    def test_tc_010_01_jpg_png_webp_accepted(self):
        """TC-010-01: 201 with url, width, height, size_bytes."""
        for name, fmt in [("a.jpg", "JPEG"), ("b.png", "PNG"), ("c.webp", "WEBP")]:
            with self.subTest(fmt=fmt):
                response = self.client.post(URL, {"file": image_file(name, fmt=fmt, size=(320, 200))},
                                            format="multipart")

                self.assertEqual(response.status_code, 201)
                body = response.json()
                self.assertEqual(set(body), {"id", "url", "width", "height", "size_bytes"})
                self.assertEqual((body["width"], body["height"]), (320, 200))
                self.assertRegex(body["url"], r"^/media/chapters/[0-9a-f]+\.webp$")
                self.assertEqual(ChapterImage.objects.get(pk=body["id"]).size_bytes, body["size_bytes"])

    def test_tc_010_02_image_over_5_mb_returns_413(self):
        """TC-010-02: > 5 MB → 413 FILE_TOO_LARGE."""
        response = self.client.post(URL, {"file": oversized_file("big.jpg", 5 * 1024 * 1024 + 1)},
                                    format="multipart")

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["error"]["code"], "FILE_TOO_LARGE")
        self.assertEqual(ChapterImage.objects.count(), 0)

    def test_tc_010_03_gif_or_renamed_text_file_returns_415(self):
        """TC-010-03: the content decides the type, not the extension."""
        for file in [image_file("anim.gif", fmt="GIF"), oversized_file("notes.jpg", 200, "image/jpeg")]:
            with self.subTest(file=file.name):
                response = self.client.post(URL, {"file": file}, format="multipart")

                self.assertEqual(response.status_code, 415)
                self.assertEqual(response.json()["error"]["code"], "UNSUPPORTED_FILE_TYPE")
        self.assertEqual(ChapterImage.objects.count(), 0)

    def test_tc_010_04_reader_gets_403_and_guest_401(self):
        """TC-010-04: reader → 403 WRITER_ROLE_REQUIRED, guest → 401."""
        reader = APIClient()
        reader.force_login(create_user())

        as_reader = reader.post(URL, {"file": image_file()}, format="multipart")
        as_guest = APIClient().post(URL, {"file": image_file()}, format="multipart")

        self.assertEqual((as_reader.status_code, as_reader.json()["error"]["code"]), (403, "WRITER_ROLE_REQUIRED"))
        self.assertEqual(as_guest.status_code, 401)

    def test_tc_010_06_exif_data_is_removed(self):
        """TC-010-06: the stored file is WebP without the EXIF (e.g. GPS) data."""
        exif = Image.Exif()
        exif[0x010F] = "SecretCamera"  # Make
        exif[0x8825] = {2: (13.0, 45.0, 0.0)}  # GPS latitude

        body = self.client.post(URL, {"file": image_file(exif=exif.tobytes())}, format="multipart").json()

        stored = ChapterImage.objects.get(pk=body["id"])
        with Image.open(stored.image.path) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(len(image.getexif()), 0)
        with open(stored.image.path, "rb") as raw:
            self.assertNotIn(b"SecretCamera", raw.read())
