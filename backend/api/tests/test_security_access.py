"""req_028 · OWASP A01 Broken Access Control, A04 data exposure."""

from django.test import TestCase
from django.urls import URLResolver, get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from accounts.tests.factories import create_admin, create_user, create_writer
from chapters.models import Chapter, ChapterStatus, UploadBatch
from chapters.tests.factories import create_chapter
from moderation.models import Ban, BanScope
from novels.models import ModerationState, Novel
from novels.tests.factories import create_novel, novel_payload
from social.models import Comment

WRITE_METHODS = ["post", "put", "patch", "delete"]

# Every write endpoint: (route as in the URL config, method, needs Writer role, needs ownership).
# TC-028-01 fails if a write route exists that is not listed here.
ACCESS_MATRIX = [
    ("api/v1/auth/logout/", "post", False, False),
    ("api/v1/me/", "patch", False, False),
    ("api/v1/me/role/", "post", False, False),
    ("api/v1/novels/", "post", True, False),
    ("api/v1/novels/<int:pk>/", "patch", True, True),
    ("api/v1/novels/<int:pk>/", "delete", True, True),
    ("api/v1/novels/<int:pk>/cover/", "put", True, True),
    ("api/v1/novels/<int:pk>/cover/", "delete", True, True),
    ("api/v1/novels/<int:pk>/restore/", "post", True, True),
    ("api/v1/novels/<int:pk>/tags/", "put", True, True),
    ("api/v1/chapters/preview/", "post", True, False),
    ("api/v1/novels/<int:novel_id>/chapters/", "post", True, True),
    ("api/v1/chapters/<int:pk>/", "patch", True, True),
    ("api/v1/chapters/<int:pk>/", "delete", True, True),
    ("api/v1/chapters/<int:pk>/restore/", "post", True, True),
    ("api/v1/images/", "post", True, False),
    ("api/v1/novels/<int:novel_id>/batches/", "post", True, True),
    ("api/v1/batches/<int:batch_id>/", "patch", True, True),
    ("api/v1/batches/<int:batch_id>/", "delete", True, True),
    ("api/v1/batches/<int:batch_id>/chapters/<int:chapter_id>/", "patch", True, True),
    ("api/v1/batches/<int:batch_id>/confirm/", "post", True, True),
    ("api/v1/novels/<int:pk>/like/", "put", False, False),
    ("api/v1/novels/<int:pk>/like/", "delete", False, False),
    ("api/v1/chapters/<int:pk>/comments/", "post", False, False),
    ("api/v1/comments/<int:pk>/", "patch", False, True),  # owner = comment author (admins cannot edit)
    ("api/v1/comments/<int:pk>/", "delete", False, True),  # owner = comment author (or an admin)
    ("api/v1/reports/", "post", False, False),  # any signed-in user (req_024)
]

# Admin-only endpoints (req_013, req_017): guest 401, everyone else 403 ADMIN_REQUIRED (TC-013-15).
# Write routes must be listed here (TC-028-01); admin GET routes are listed too so they are checked.
ADMIN_ROUTES = [
    ("api/v1/admin/novels/<int:pk>/ban/", "post"),
    ("api/v1/admin/novels/<int:pk>/unban/", "post"),
    ("api/v1/admin/novels/<int:pk>/", "delete"),
    ("api/v1/admin/chapters/<int:pk>/ban/", "post"),
    ("api/v1/admin/chapters/<int:pk>/unban/", "post"),
    ("api/v1/admin/chapters/<int:pk>/", "delete"),
    ("api/v1/admin/bans/", "get"),
    ("api/v1/admin/bans/", "post"),
    ("api/v1/admin/bans/<int:pk>/lift/", "post"),
    ("api/v1/admin/users/", "get"),
    ("api/v1/admin/tags/", "post"),
    ("api/v1/admin/tags/<int:pk>/", "delete"),
    ("api/v1/admin/reports/", "get"),
    ("api/v1/admin/reports/<int:pk>/resolve/", "post"),
    ("api/v1/admin/banned-content/", "get"),
]

# Write endpoints open to guests on purpose: (route, method) → reason. Keep this list short.
PUBLIC_WRITES = {
    ("api/v1/stats/visit/", "post"): "counts guest visits too (req_019); stores only the anon_id cookie; throttled",
}


def _routes(patterns, prefix=""):
    for pattern in patterns:
        route = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            yield from _routes(pattern.url_patterns, route)
        else:
            yield route, pattern.callback


def discovered_write_routes():
    found = set()
    for route, callback in _routes(get_resolver().url_patterns):
        view_class = getattr(callback, "cls", None)  # DRF views only
        if view_class is None or not route.startswith("api/v1/"):
            continue
        for method in WRITE_METHODS:
            if method in view_class.http_method_names and hasattr(view_class, method):
                found.add((route, method))
    return found


class AccessControlMatrixTests(TestCase):
    def setUp(self):
        self.owner = create_writer()
        self.novel = create_novel(self.owner)
        self.chapter = create_chapter(self.novel, 1)
        self.batch = UploadBatch.objects.create(novel=self.novel, created_by=self.owner)
        self.batch_chapter = create_chapter(self.novel, 2, status=ChapterStatus.DRAFT, batch=self.batch)
        self.comment = Comment.objects.create(chapter=self.chapter, user=self.owner, body="Hello")

    def _url(self, route):
        if route.startswith("api/v1/comments/"):
            pk = self.comment.pk
        elif route.startswith("api/v1/chapters/"):
            pk = self.chapter.pk
        else:
            pk = self.novel.pk
        return "/" + (route.replace("<int:pk>", str(pk)).replace("<int:novel_id>", str(self.novel.pk))
                      .replace("<int:batch_id>", str(self.batch.pk))
                      .replace("<int:chapter_id>", str(self.batch_chapter.pk)))

    def _body(self, route, method):
        # One body that is valid for every write endpoint, so only the permission decides the result.
        return {**novel_payload(), "role": "WRITER", "content_html": "<p>x</p>", "body": "x", "tag_ids": []}

    def test_tc_028_01_matrix_covers_every_write_route(self):
        """TC-028-01: every write route in the URL config is listed in ACCESS_MATRIX."""
        listed = {(route, method) for route, method, *_ in ACCESS_MATRIX} | set(PUBLIC_WRITES) | {
            (route, method) for route, method in ADMIN_ROUTES if method in WRITE_METHODS}

        self.assertEqual(discovered_write_routes() - listed, set(), "add the new write route to ACCESS_MATRIX")
        self.assertEqual(listed - discovered_write_routes(), set(), "ACCESS_MATRIX lists a route that is gone")

    def test_tc_028_01_guest_gets_401_on_every_write(self):
        """TC-028-01: guest → 401 NOT_AUTHENTICATED on every write endpoint."""
        for route, method, *_ in ACCESS_MATRIX:
            with self.subTest(route=route, method=method):
                response = getattr(APIClient(), method)(self._url(route), self._body(route, method), format="json")

                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")

    def test_tc_028_01_reader_gets_403_on_writer_endpoints(self):
        """TC-028-01: reader → 403 WRITER_ROLE_REQUIRED on Writer endpoints."""
        client = APIClient()
        client.force_login(create_user())
        for route, method, needs_writer, _ in ACCESS_MATRIX:
            if not needs_writer:
                continue
            with self.subTest(route=route, method=method):
                response = getattr(client, method)(self._url(route), self._body(route, method), format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "WRITER_ROLE_REQUIRED")

    def test_tc_028_01_other_writer_gets_403_on_owner_endpoints(self):
        """TC-028-01: writer who is not the owner → 403 NOT_OWNER; the novel is unchanged."""
        client = APIClient()
        client.force_login(create_writer())
        for route, method, _, needs_owner in ACCESS_MATRIX:
            if not needs_owner:
                continue
            with self.subTest(route=route, method=method):
                response = getattr(client, method)(self._url(route), self._body(route, method), format="json")

                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["error"]["code"], "NOT_OWNER")
        self.novel.refresh_from_db()
        self.assertEqual(self.novel.state, ModerationState.ACTIVE)


class AdminOnlyTests(TestCase):
    def setUp(self):
        writer = create_writer()
        self.novel = create_novel(writer)
        self.chapter = create_chapter(self.novel, 1)
        self.ban = Ban.objects.create(user=create_user(), scope=BanScope.SITE)

    def _url(self, route):
        if route.startswith("api/v1/admin/chapters/"):
            pk = self.chapter.pk
        elif route.startswith("api/v1/admin/bans/"):
            pk = self.ban.pk
        else:
            pk = self.novel.pk
        return "/" + route.replace("<int:pk>", str(pk))

    def test_tc_013_15_non_admins_get_403_admin_required(self):
        """TC-013-15: reader and writer call every /admin/ endpoint → 403 ADMIN_REQUIRED; guest → 401."""
        for user in (create_user(), create_writer()):
            client = APIClient()
            client.force_login(user)
            for route, method in ADMIN_ROUTES:
                with self.subTest(role=user.active_role, route=route, method=method):
                    response = getattr(client, method)(self._url(route), {}, format="json")

                    self.assertEqual(response.status_code, 403)
                    self.assertEqual(response.json()["error"]["code"], "ADMIN_REQUIRED")
        for route, method in ADMIN_ROUTES:
            with self.subTest(role="guest", route=route, method=method):
                response = getattr(APIClient(), method)(self._url(route), {}, format="json")

                self.assertEqual(response.status_code, 401)
        self.novel.refresh_from_db()
        self.ban.refresh_from_db()
        self.assertEqual(self.novel.state, ModerationState.ACTIVE)
        self.assertIsNone(self.ban.lifted_at)

    def test_admin_routes_need_is_admin_only(self):
        """An admin in the Reader role can moderate: admin is a flag, not a role."""
        client = APIClient()
        client.force_login(create_admin())

        self.assertEqual(client.get("/api/v1/admin/bans/").status_code, 200)


class MassAssignmentTests(TestCase):
    def test_tc_028_02_novel_server_owned_fields_are_ignored(self):
        """TC-028-02: writer, state and counters cannot be set through POST / PATCH /novels/."""
        writer, victim = create_writer(), create_writer()
        client = APIClient()
        client.force_login(writer)
        forged = {"writer": victim.id, "state": "BANNED", "total_likes": 999, "total_reads": 999,
                  "last_published_at": "2020-01-01T00:00:00Z", "id": 424242}

        created = client.post("/api/v1/novels/", novel_payload(**forged), format="json")
        novel = Novel.objects.get(pk=created.json()["id"])
        client.patch(f"/api/v1/novels/{novel.id}/", forged, format="json")
        novel.refresh_from_db()

        self.assertNotEqual(novel.pk, 424242)
        self.assertEqual(novel.writer, writer)
        self.assertEqual(novel.state, ModerationState.ACTIVE)
        self.assertEqual((novel.total_likes, novel.total_reads), (0, 0))
        self.assertIsNone(novel.last_published_at)

    def test_tc_028_02_chapter_server_owned_fields_are_ignored(self):
        """TC-028-02: novel, position, status, dates and state cannot be set through POST / PATCH chapters."""
        writer = create_writer()
        own, victims = create_novel(writer), create_novel(create_writer())
        client = APIClient()
        client.force_login(writer)
        forged = {"novel": victims.id, "position": 99, "status": "DRAFT", "state": "BANNED", "id": 515151,
                  "published_at": "2020-01-01T00:00:00Z", "publish_at": "2030-01-01T00:00:00Z"}

        created = client.post(f"/api/v1/novels/{own.id}/chapters/",
                              {"title": "x", "content_html": "<p>x</p>", **forged}, format="json")
        chapter = Chapter.objects.get(pk=created.json()["id"])
        client.patch(f"/api/v1/chapters/{chapter.id}/", forged, format="json")
        chapter.refresh_from_db()

        self.assertNotEqual(chapter.pk, 515151)
        self.assertEqual((chapter.novel, chapter.position), (own, 1))
        self.assertEqual((chapter.status, chapter.state), (ChapterStatus.PUBLISHED, ModerationState.ACTIVE))
        self.assertIsNone(chapter.publish_at)
        self.assertGreater(chapter.published_at.year, 2020)
        self.assertEqual(victims.chapters.count(), 0)

    def test_tc_028_02_user_cannot_raise_own_privileges(self):
        """TC-028-02: PATCH /me/ ignores is_admin, is_staff, is_superuser, email and active_role."""
        user = create_user(email="me@gmail.com")
        client = APIClient()
        client.force_login(user)

        client.patch("/api/v1/me/", {"is_admin": True, "is_staff": True, "is_superuser": True,
                                     "email": "admin@site.com", "active_role": "WRITER"}, format="json")

        user = User.objects.get(pk=user.pk)
        self.assertEqual((user.is_admin, user.is_staff, user.is_superuser), (False, False, False))
        self.assertEqual(user.email, "me@gmail.com")
        self.assertEqual(user.active_role, "READER")


class LinkSchemeTests(TestCase):
    def test_tc_028_03_related_links_must_be_http_or_https(self):
        """TC-028-03: javascript:, data:, file: and ftp: links → 400 VALIDATION_ERROR."""
        client = APIClient()
        client.force_login(create_writer())
        for url in ["javascript:alert(1)", "data:text/html,<script>alert(1)</script>",
                    "file:///etc/passwd", "ftp://example.com/novel.txt"]:
            with self.subTest(url=url):
                response = client.post(
                    "/api/v1/novels/", novel_payload(related_links=[{"label": "x", "url": url}]), format="json"
                )

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
                self.assertIn("related_links", response.json()["error"]["details"])
        self.assertEqual(Novel.objects.count(), 0)

    def test_tc_028_03_https_link_is_accepted(self):
        client = APIClient()
        client.force_login(create_writer())

        response = client.post(
            "/api/v1/novels/", novel_payload(related_links=[{"label": "x", "url": "https://example.com/n1"}]),
            format="json",
        )

        self.assertEqual(response.status_code, 201)


class DataExposureTests(TestCase):
    def test_tc_028_07_public_novel_detail_does_not_expose_writer_email(self):
        """TC-028-07: writer object is UserPublic only (id, display_name, avatar_url)."""
        writer = create_writer(email="private.writer@gmail.com")
        novel = create_novel(writer)

        response = APIClient().get(f"/api/v1/novels/{novel.id}/")

        self.assertEqual(set(response.json()["writer"]), {"id", "display_name", "avatar_url"})
        self.assertNotIn("private.writer@gmail.com", response.content.decode())

    def test_tc_028_07_public_responses_never_contain_emails(self):
        """TC-028-07: Home, novel, chapter list, chapter and comments never contain anyone's email."""
        from social.models import Like

        writer = create_writer(email="hidden.writer@gmail.com")
        fan = create_user(email="hidden.fan@gmail.com")
        novel = create_novel(writer, last_published_at=timezone.now())
        chapter = create_chapter(novel, 1)
        Like.objects.create(user=fan, novel=novel)
        Comment.objects.create(chapter=chapter, user=fan, body="Nice")
        client = APIClient()
        client.force_login(fan)

        for url in ["/api/v1/home/", f"/api/v1/novels/{novel.id}/", f"/api/v1/novels/{novel.id}/chapters/",
                    f"/api/v1/chapters/{chapter.id}/", f"/api/v1/chapters/{chapter.id}/comments/"]:
            with self.subTest(url=url):
                body = client.get(url).content.decode()
                self.assertNotIn("hidden.writer@gmail.com", body)
                self.assertNotIn("hidden.fan@gmail.com", body)
