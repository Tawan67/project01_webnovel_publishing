"""req_028 · OWASP A05 Injection (SQL injection)."""

import re
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User
from accounts.tests.factories import create_user, create_writer
from chapters.tests.factories import create_chapter
from chapters.models import ChapterStatus
from novels.models import Novel
from novels.tests.factories import create_novel, novel_payload

SQL_PAYLOADS = [
    "' OR '1'='1",
    "1; DROP TABLE novels_novel; --",
    "Robert'); DROP TABLE accounts_user;--",
    "1 UNION SELECT email, password FROM accounts_user --",
    "\\'; SELECT pg_sleep(5); --",
]

APP_DIRS = ["accounts", "api", "chapters", "config", "moderation", "novels", "social", "stats"]
RAW_SQL = re.compile(r"\.raw\(|\.extra\(|cursor\(|RawSQL\(")


class SqlInjectionTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self.client = APIClient()
        self.client.force_login(self.writer)

    def _tables_intact(self):
        tables = connection.introspection.table_names()
        self.assertIn("novels_novel", tables)
        self.assertIn("accounts_user", tables)

    def test_tc_028_08_payloads_in_json_body_are_stored_as_text(self):
        """TC-028-08: injection payloads in POST / PATCH bodies are saved literally."""
        for payload in SQL_PAYLOADS:
            with self.subTest(payload=payload):
                created = self.client.post(
                    "/api/v1/novels/", novel_payload(title=payload, author_name=payload, synopsis=payload),
                    format="json",
                )
                self.assertEqual(created.status_code, 201)
                novel = Novel.objects.get(pk=created.json()["id"])
                self.assertEqual((novel.title, novel.author_name), (payload, payload))

                name = payload[:50].strip()  # req_031: display names are 1–50 characters, trimmed
                updated = self.client.patch("/api/v1/me/", {"display_name": name}, format="json")
                self.assertEqual(updated.json()["display_name"], name)
        self.assertEqual(Novel.objects.count(), len(SQL_PAYLOADS))
        self._tables_intact()

    def test_tc_028_08_payloads_in_chapter_body_are_stored_as_text(self):
        """TC-028-08: payloads in chapter title / content are plain text (content is also HTML-sanitised)."""
        novel = create_novel(self.writer)
        for payload in SQL_PAYLOADS:
            with self.subTest(payload=payload):
                created = self.client.post(f"/api/v1/novels/{novel.id}/chapters/",
                                           {"title": payload, "content_html": f"<p>{payload}</p>"}, format="json")
                self.assertEqual(created.status_code, 201)
                self.assertEqual(created.json()["title"], payload)
                self.assertTrue(created.json()["content_html"].startswith("<p>"))
        self._tables_intact()

    def test_tc_028_08_payloads_in_path_return_404(self):
        """TC-028-08: ids in the path are integers; anything else → 404, never a query error."""
        create_novel(self.writer)
        for payload in SQL_PAYLOADS:
            for url in [f"/api/v1/novels/{payload}/", f"/api/v1/novels/{payload}/chapters/"]:
                with self.subTest(url=url):
                    response = APIClient().get(url)

                    self.assertEqual(response.status_code, 404)
        self._tables_intact()

    def test_tc_028_08_payloads_in_query_params_are_harmless(self):
        """TC-028-08: query params with payloads are ignored or rejected, no 500 and no extra rows."""
        novel = create_novel(self.writer)
        create_chapter(novel, 1)
        create_chapter(novel, 2, status=ChapterStatus.DRAFT)
        guest = APIClient()
        for payload in SQL_PAYLOADS:
            with self.subTest(payload=payload):
                chapters = guest.get(f"/api/v1/novels/{novel.id}/chapters/", {"include": payload})

                self.assertEqual(chapters.status_code, 200)
                self.assertEqual([c["position"] for c in chapters.json()], [1])  # no draft leaked

    def test_tc_028_08_role_payload_is_rejected(self):
        response = self.client.post("/api/v1/me/role/", {"role": "WRITER' OR '1'='1"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")


@override_settings(ROOT_URLCONF="api.tests.urls")
class PaginationInjectionTests(TestCase):
    def test_tc_028_08_payloads_in_pagination_params(self):
        """TC-028-08: page / page_size with payloads → 404 invalid page or default size, never 500."""
        for _ in range(3):
            create_user()
        for payload in SQL_PAYLOADS:
            with self.subTest(payload=payload):
                page = APIClient().get("/api/v1/_test/users/", {"page": payload})
                size = APIClient().get("/api/v1/_test/users/", {"page_size": payload})

                self.assertEqual(page.status_code, 404)
                self.assertEqual(page.json()["error"]["code"], "NOT_FOUND")
                self.assertEqual(size.status_code, 200)
                self.assertEqual(size.json()["count"], User.objects.count())


class NoRawSqlTests(TestCase):
    def test_tc_028_09_app_code_uses_only_the_orm(self):
        """TC-028-09: no .raw(), .extra(), cursor() or RawSQL() in app code (migrations / tests excluded)."""
        base = Path(settings.BASE_DIR)
        offenders = []
        for app in APP_DIRS:
            for path in (base / app).rglob("*.py"):
                parts = set(path.relative_to(base).parts)
                if "migrations" in parts or "tests" in parts:
                    continue
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if RAW_SQL.search(line):
                        offenders.append(f"{path.relative_to(base)}:{number}: {line.strip()}")

        self.assertEqual(offenders, [], "raw SQL needs a security review (req_028, A05)")
