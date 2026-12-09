"""GET /novels/ — public list with filters and sort (req_020)."""

from datetime import datetime, timedelta, timezone as dt_timezone

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from moderation.models import Ban, BanScope
from novels.models import ModerationState, Tag
from novels.tests.factories import create_novel

T0 = datetime(2026, 12, 1, tzinfo=dt_timezone.utc)


def titles(response):
    return [n["title"] for n in response.json()["results"]]


class NovelListTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self.romance, self.drama = Tag.objects.get(name="romance"), Tag.objects.get(name="drama")

    def get(self, query=""):
        return APIClient().get(f"/api/v1/novels/{query}")

    def test_tc_020_09_tags_must_all_match(self):
        """TC-020-09: ?tags=romance,drama → only novels that have both tags."""
        both = create_novel(self.writer, title="Both")
        both.tags.add(self.romance, self.drama)
        create_novel(self.writer, title="Romance only").tags.add(self.romance)
        create_novel(self.writer, title="None")

        response = self.get("?tags=romance,drama")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(titles(response), ["Both"])
        self.assertEqual(titles(self.get("?tags=romance")), ["Romance only", "Both"])

    def test_tc_016_02_writer_filter_lists_only_visible_novels(self):
        """TC-016-02: ?writer={id} → only that writer's visible novels."""
        create_novel(self.writer, title="Mine")
        create_novel(self.writer, title="Banned", state=ModerationState.BANNED)
        create_novel(self.writer, title="Deleted", state=ModerationState.DELETED)
        create_novel(create_writer(), title="Someone else's")

        self.assertEqual(titles(self.get(f"?writer={self.writer.id}")), ["Mine"])

    def test_tc_020_11_filters_combine(self):
        """TC-020-11: writer, type, status and tags together; the result is a paginated NovelCard list."""
        match = create_novel(self.writer, title="Match", type="TRANSLATED", status="COMPLETED")
        match.tags.add(self.romance)
        create_novel(self.writer, title="Wrong type", type="ORIGINAL", status="COMPLETED").tags.add(self.romance)
        create_novel(self.writer, title="Wrong status", type="TRANSLATED", status="ONGOING").tags.add(self.romance)
        create_novel(create_writer(), title="Other writer", type="TRANSLATED", status="COMPLETED").tags.add(self.romance)

        response = self.get(f"?writer={self.writer.id}&type=TRANSLATED&status=COMPLETED&tags=romance")

        self.assertEqual(titles(response), ["Match"])
        body = response.json()
        self.assertEqual(body["count"], 1)
        self.assertEqual(set(body["results"][0]), {
            "id", "title", "cover_url", "author_name", "writer", "type", "status", "rating", "tags",
            "total_reads", "total_likes", "last_published_at"})

    def test_tc_020_12_sort_orders(self):
        """TC-020-12: recent (no chapter last) / likes / reads."""
        create_novel(self.writer, title="Old", last_published_at=T0, total_likes=5, total_reads=1)
        create_novel(self.writer, title="New", last_published_at=T0 + timedelta(days=1), total_likes=1, total_reads=9)
        create_novel(self.writer, title="Empty", total_likes=3, total_reads=5)

        self.assertEqual(titles(self.get()), ["New", "Old", "Empty"])
        self.assertEqual(titles(self.get("?sort=recent")), ["New", "Old", "Empty"])
        self.assertEqual(titles(self.get("?sort=likes")), ["Old", "Empty", "New"])
        self.assertEqual(titles(self.get("?sort=reads")), ["New", "Empty", "Old"])

    def test_tc_020_13_hidden_novels_and_unknown_tag(self):
        """TC-020-13: deleted / banned novels and site-banned writers' novels are never listed; unknown slug → empty."""
        create_novel(self.writer, title="Visible")
        create_novel(self.writer, title="Deleted", state=ModerationState.DELETED)
        create_novel(self.writer, title="Banned", state=ModerationState.BANNED)
        banned_writer = create_writer()
        create_novel(banned_writer, title="Site-banned writer")
        Ban.objects.create(user=banned_writer, scope=BanScope.SITE)

        self.assertEqual(titles(self.get()), ["Visible"])
        unknown = self.get("?tags=no-such-tag")
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(titles(unknown), [])

    def test_tc_020_14_invalid_params_return_400(self):
        """TC-020-14: bad type / status / sort / writer, or more than 10 tags → 400 VALIDATION_ERROR."""
        too_many = ",".join(f"t{i}" for i in range(11))
        for query in ("?type=X", "?status=X", "?sort=X", "?sort=relevance", "?writer=abc", f"?tags={too_many}"):
            with self.subTest(query=query):
                response = self.get(query)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_signed_in_reader_sees_the_same_list(self):
        create_novel(self.writer, title="Visible")
        client = APIClient()
        client.force_login(create_user())

        self.assertEqual(titles(client.get("/api/v1/novels/")), ["Visible"])
