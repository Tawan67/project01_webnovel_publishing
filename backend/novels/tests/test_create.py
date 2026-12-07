from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from novels.models import Novel, NovelType
from novels.tests.factories import create_tag, novel_payload

URL = "/api/v1/novels/"


class CreateNovelPermissionTests(TestCase):
    def test_tc_003_04_reader_cannot_create_novel(self):
        """TC-003-04: reader POST /novels/ → 403 WRITER_ROLE_REQUIRED."""
        client = APIClient()
        client.force_login(create_user())

        response = client.post(URL, novel_payload(), format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "WRITER_ROLE_REQUIRED")
        self.assertEqual(Novel.objects.count(), 0)

    def test_guest_cannot_create_novel(self):
        response = APIClient().post(URL, novel_payload(), format="json")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")


class CreateNovelTests(TestCase):
    def setUp(self):
        self.writer = create_writer(display_name="Tawan")
        self.client = APIClient()
        self.client.force_login(self.writer)

    def test_tc_003_05_writer_creates_novel_and_owns_it(self):
        """TC-003-05: writer POST /novels/ with required fields → 201; owner = the writer."""
        body = {"title": "Dark Magic Academy", "type": "ORIGINAL", "status": "ONGOING",
                "rating": "GENERAL", "author_name": "Mira"}

        response = self.client.post(URL, body, format="json")

        self.assertEqual(response.status_code, 201)
        novel = Novel.objects.get(pk=response.json()["id"])
        self.assertEqual(novel.writer, self.writer)
        self.assertEqual(response.json()["writer"]["id"], self.writer.id)
        self.assertTrue(response.json()["is_owner"])

    def test_tc_003_05_missing_required_fields_returns_400(self):
        """TC-003-05: required fields are title, type, status, rating, author_name."""
        response = self.client.post(URL, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            set(response.json()["error"]["details"]),
            {"title", "type", "status", "rating", "author_name"},
        )

    def test_tc_007_04_original_novel_rejects_translated_fields(self):
        """TC-007-04: create ORIGINAL novel with original_title → 400 VALIDATION_ERROR."""
        response = self.client.post(URL, novel_payload(type="ORIGINAL", original_title="暗黒魔法学院"), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("original_title", response.json()["error"]["details"])
        self.assertEqual(Novel.objects.count(), 0)

    def test_tc_007_05_translator_defaults_to_writer_display_name(self):
        """TC-007-05: create TRANSLATED novel without translator → translator = writer's display_name."""
        response = self.client.post(
            URL, novel_payload(type="TRANSLATED", original_title="暗黒魔法学院", original_language="Japanese"),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["translator"], "Tawan")
        self.assertEqual(response.json()["original_title"], "暗黒魔法学院")

    def test_translated_novel_keeps_given_translator(self):
        response = self.client.post(URL, novel_payload(type="TRANSLATED", translator="Someone Else"), format="json")

        self.assertEqual(response.json()["translator"], "Someone Else")

    def test_create_with_tags_and_related_links(self):
        """tag_ids and related_links are saved; tags at creation do not start the cooldown."""
        romance, drama = create_tag("romance"), create_tag("drama")
        body = novel_payload(
            tag_ids=[romance.id, drama.id],
            related_links=[{"label": "Original (Syosetu)", "url": "https://ncode.syosetu.com/n1234/"}],
        )

        response = self.client.post(URL, body, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual({t["slug"] for t in response.json()["tags"]}, {"romance", "drama"})
        self.assertEqual(response.json()["related_links"][0]["label"], "Original (Syosetu)")
        self.assertIsNone(Novel.objects.get().tags_changed_at)

    def test_unknown_tag_id_returns_400(self):
        response = self.client.post(URL, novel_payload(tag_ids=[999]), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("tag_ids", response.json()["error"]["details"])

    def test_writer_cannot_set_read_only_counters(self):
        response = self.client.post(URL, novel_payload(total_likes=999, state="BANNED"), format="json")

        novel = Novel.objects.get(pk=response.json()["id"])
        self.assertEqual(novel.total_likes, 0)
        self.assertEqual(novel.state, "ACTIVE")
        self.assertEqual(novel.type, NovelType.ORIGINAL)
