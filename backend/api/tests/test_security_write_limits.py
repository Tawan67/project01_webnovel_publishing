"""req_028 · OWASP A06: stricter per-user limits on comments and likes (TC-028-20)."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from accounts.tests.factories import create_user, create_writer
from chapters.tests.factories import create_chapter
from novels.tests.factories import create_novel
from social.models import Comment

TEST_RATES = {"anon": "100/min", "user": "100/min", "comment": "2/min", "like": "3/min", "profile": "10/hour"}


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
@patch.object(SimpleRateThrottle, "THROTTLE_RATES", TEST_RATES)
class WriteRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.novel = create_novel(create_writer())
        self.chapter = create_chapter(self.novel, 1)
        self.url = f"/api/v1/chapters/{self.chapter.id}/comments/"

    def client_for(self, user=None):
        client = APIClient()
        client.force_login(user or create_user())
        return client

    def test_tc_028_20_comment_posting_is_limited_per_user(self):
        """TC-028-20: over the comment rate → 429 THROTTLED; another user still posts; reading is not counted."""
        client = self.client_for()
        statuses = [client.post(self.url, {"body": f"Hi {i}"}, format="json").status_code for i in range(3)]
        reads = [client.get(self.url).status_code for _ in range(5)]
        other = self.client_for().post(self.url, {"body": "Me too"}, format="json")

        self.assertEqual(statuses, [201, 201, 429])
        self.assertEqual(reads, [200] * 5)
        self.assertEqual(other.status_code, 201)

    def test_tc_028_20_throttled_comment_has_error_shape(self):
        client = self.client_for()
        for i in range(2):
            client.post(self.url, {"body": f"Hi {i}"}, format="json")

        response = client.post(self.url, {"body": "One more"}, format="json")

        self.assertEqual(response.json()["error"]["code"], "THROTTLED")
        self.assertGreater(response.json()["error"]["details"]["retry_after"], 0)

    def test_tc_028_20_like_toggling_is_limited_per_user(self):
        """TC-028-20: like / unlike over the like rate → 429."""
        client = self.client_for()
        url = f"/api/v1/novels/{self.novel.id}/like/"
        statuses = [(client.put if i % 2 == 0 else client.delete)(url).status_code for i in range(4)]

        self.assertEqual(statuses, [200, 200, 200, 429])

    def test_views_without_a_write_scope_are_not_affected(self):
        writer = create_writer()
        client = self.client_for(writer)
        novel = create_novel(writer)

        statuses = [client.patch(f"/api/v1/novels/{novel.id}/", {"synopsis": str(i)}, format="json").status_code
                    for i in range(5)]

        self.assertEqual(statuses, [200] * 5)

    def test_tc_028_20_comment_edits_share_the_comment_limit_but_deletes_do_not(self):
        """TC-028-20: editing counts toward the comment rate; deleting (e.g. an admin removing spam) does not."""
        user = create_user()
        client = self.client_for(user)
        comments = [Comment.objects.create(chapter=self.chapter, user=user, body=f"c{i}") for i in range(5)]
        edit_url = f"/api/v1/comments/{comments[0].id}/"

        edits = [client.patch(edit_url, {"body": f"edit {i}"}, format="json").status_code for i in range(3)]
        deletes = [client.delete(f"/api/v1/comments/{c.id}/").status_code for c in comments[1:]]

        self.assertEqual(edits, [200, 200, 429])
        self.assertEqual(deletes, [204] * 4)

    def test_tc_028_21_profile_changes_are_limited_per_user(self):
        """TC-028-21: 11th PATCH /me/ within an hour → 429; GET /me/ and other users are not affected."""
        client = self.client_for()
        statuses = [client.patch("/api/v1/me/", {"display_name": f"Name {i}"}, format="json").status_code
                    for i in range(11)]
        read = client.get("/api/v1/me/")
        other = self.client_for().patch("/api/v1/me/", {"display_name": "Someone"}, format="json")

        self.assertEqual(statuses, [200] * 10 + [429])
        self.assertEqual(read.status_code, 200)
        self.assertEqual(read.json()["display_name"], "Name 9")
        self.assertEqual(other.status_code, 200)
