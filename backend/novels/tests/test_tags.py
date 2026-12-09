from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_writer
from novels.models import ModerationState, Novel, Tag
from novels.tests.factories import create_novel, create_tag, novel_payload


class TagTests(TestCase):
    def setUp(self):
        self.admin = APIClient()
        self.admin.force_login(create_admin())

    def test_tc_020_01_starter_tags_exist(self):
        """TC-020-01: GET /tags/ on a fresh database → romance, comedy, glue, drama (public, by name)."""
        response = APIClient().get("/api/v1/tags/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([t["name"] for t in response.json()], ["comedy", "drama", "glue", "romance"])
        self.assertEqual(set(response.json()[0]), {"id", "name", "slug"})

    def test_tc_020_02_admin_creates_tag(self):
        """TC-020-02: new name → 201 Tag (trimmed, lower-cased); duplicate → 400; non-admin → 403."""
        response = self.admin.post("/api/v1/admin/tags/", {"name": "  Slice of  Life "}, format="json")
        duplicate = self.admin.post("/api/v1/admin/tags/", {"name": "ROMANCE"}, format="json")
        writer = APIClient()
        writer.force_login(create_writer())
        forbidden = writer.post("/api/v1/admin/tags/", {"name": "action"}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual({k: response.json()[k] for k in ("name", "slug")}, {"name": "slice of life", "slug": "slice-of-life"})
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(forbidden.json()["error"]["code"], "ADMIN_REQUIRED")
        self.assertFalse(Tag.objects.filter(name="action").exists())

    def test_thai_tag_names_are_allowed(self):
        response = self.admin.post("/api/v1/admin/tags/", {"name": "แฟนตาซี"}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["slug"], "แฟนตาซี")

    def test_blank_or_symbol_only_name_is_rejected(self):
        for name in ("", "   ", "!!!"):
            with self.subTest(name=name):
                self.assertEqual(self.admin.post("/api/v1/admin/tags/", {"name": name}, format="json").status_code, 400)

    def test_tc_020_03_delete_removes_tag_from_novels(self):
        """TC-020-03: DELETE /admin/tags/{id}/ → 204; the tag is gone from every novel."""
        tag = create_tag("romance")
        novel = create_novel(create_writer())
        novel.tags.add(tag, create_tag("drama"))

        response = self.admin.delete(f"/api/v1/admin/tags/{tag.id}/")

        self.assertEqual(response.status_code, 204)
        self.assertEqual([t.name for t in novel.tags.all()], ["drama"])
        self.assertEqual(APIClient().get(f"/api/v1/novels/{novel.id}/").json()["tags"][0]["name"], "drama")
        self.assertEqual(self.admin.delete(f"/api/v1/admin/tags/{tag.id}/").status_code, 404)


NOW = datetime(2026, 12, 7, 15, 0, tzinfo=dt_timezone.utc)


def at(when):
    return mock.patch("django.utils.timezone.now", return_value=when)


class NovelTagChangeTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.client = APIClient()
        self.client.force_login(self.owner)
        self.romance, self.drama, self.glue = (Tag.objects.get(name=n) for n in ("romance", "drama", "glue"))

    def put_tags(self, novel, *tags):
        return self.client.put(f"/api/v1/novels/{novel.id}/tags/", {"tag_ids": [t.id for t in tags]}, format="json")

    def test_tc_020_04_creation_does_not_start_cooldown(self):
        """TC-020-04: tags chosen at creation, then PUT /tags/ straight away → 200."""
        created = self.client.post("/api/v1/novels/", novel_payload(tag_ids=[self.romance.id]), format="json")
        novel = Novel.objects.get(pk=created.json()["id"])
        self.assertIsNone(created.json()["tags_changed_at"])

        with at(NOW):
            response = self.put_tags(novel, self.drama, self.glue)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([t["name"] for t in response.json()["tags"]], ["drama", "glue"])
        self.assertEqual(response.json()["tags_changed_at"], "2026-12-07T15:00:00Z")
        self.assertEqual(response.json()["next_tag_change_at"], "2026-12-14T15:00:00Z")
        self.assertEqual(set(novel.tags.all()), {self.drama, self.glue})

    def test_tc_020_05_second_change_within_7_days_returns_409(self):
        """TC-020-05: a second change within 7 days → 409 TAG_COOLDOWN with next_tag_change_at; tags unchanged."""
        novel = create_novel(self.owner)
        with at(NOW):
            self.put_tags(novel, self.romance)
        with at(NOW + timedelta(days=6, hours=23)):
            response = self.put_tags(novel, self.drama)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "TAG_COOLDOWN")
        self.assertEqual(response.json()["error"]["details"], {"next_tag_change_at": "2026-12-14T15:00:00Z"})
        self.assertEqual(list(novel.tags.all()), [self.romance])

    def test_tc_020_06_change_after_7_days_is_allowed(self):
        """TC-020-06: exactly 7 days later → 200, and the cooldown starts again."""
        novel = create_novel(self.owner)
        with at(NOW):
            self.put_tags(novel, self.romance)
        with at(NOW + timedelta(days=7)):
            response = self.put_tags(novel, self.drama)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["next_tag_change_at"], "2026-12-21T15:00:00Z")

    def test_tc_020_07_cooldown_is_per_novel(self):
        """TC-020-07: changing novel A does not block novel B."""
        novel_a, novel_b = create_novel(self.owner), create_novel(self.owner)
        with at(NOW):
            self.put_tags(novel_a, self.romance)
            response = self.put_tags(novel_b, self.romance)

        self.assertEqual(response.status_code, 200)

    def test_tc_020_08_non_owner_and_unknown_tag(self):
        """TC-020-08: another writer → 403 NOT_OWNER; unknown tag id → 400 VALIDATION_ERROR."""
        novel = create_novel(self.owner)
        other = APIClient()
        other.force_login(create_writer())

        forbidden = other.put(f"/api/v1/novels/{novel.id}/tags/", {"tag_ids": [self.romance.id]}, format="json")
        unknown = self.client.put(f"/api/v1/novels/{novel.id}/tags/", {"tag_ids": [999999]}, format="json")

        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(forbidden.json()["error"]["code"], "NOT_OWNER")
        self.assertEqual(unknown.status_code, 400)
        self.assertEqual(unknown.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertFalse(novel.tags.exists())

    def test_tc_020_10_same_tags_again_is_not_a_change(self):
        """TC-020-10: the same set during the cooldown → 200; tags_changed_at is not moved."""
        novel = create_novel(self.owner)
        with at(NOW):
            self.put_tags(novel, self.romance, self.drama)
        with at(NOW + timedelta(days=1)):
            response = self.put_tags(novel, self.drama, self.romance)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["tags_changed_at"], "2026-12-07T15:00:00Z")

    def test_removing_all_tags_is_a_change(self):
        novel = create_novel(self.owner)
        novel.tags.add(self.romance)

        response = self.put_tags(novel)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["tags"], [])
        self.assertFalse(novel.tags.exists())

    def test_deleted_novel_returns_404(self):
        novel = create_novel(self.owner, state=ModerationState.DELETED)

        self.assertEqual(self.put_tags(novel, self.romance).status_code, 404)

    def test_detail_hides_cooldown_from_non_owners(self):
        novel = create_novel(self.owner)
        with at(NOW):
            self.put_tags(novel, self.romance)

        detail = APIClient().get(f"/api/v1/novels/{novel.id}/").json()

        self.assertIsNone(detail["tags_changed_at"])
        self.assertIsNone(detail["next_tag_change_at"])
