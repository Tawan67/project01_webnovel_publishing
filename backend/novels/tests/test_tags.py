from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_admin, create_writer
from novels.models import Tag
from novels.tests.factories import create_novel, create_tag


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
