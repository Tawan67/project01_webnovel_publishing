"""Title search (req_015): tokeniser, title_tokens and GET /novels/?q=."""

from urllib.parse import urlencode

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_writer
from moderation.models import Ban, BanScope
from novels.models import ModerationState, Novel, Tag
from novels.search import tokenize
from novels.tests.factories import create_novel


def titles(response):
    return [n["title"] for n in response.json()["results"]]


class TokenizeTests(SimpleTestCase):
    def test_tc_015_01_english_split_on_spaces_and_lower_case(self):
        """TC-015-01: "Dark  Magic" → ["dark", "magic"]."""
        self.assertEqual(tokenize("Dark  Magic"), ["dark", "magic"])

    def test_tc_015_02_thai_segmented_without_spaces(self):
        """TC-015-02: "ระบบเวทมนตร์" → ["ระบบ", "เวทมนตร์"]."""
        self.assertEqual(tokenize("ระบบเวทมนตร์"), ["ระบบ", "เวทมนตร์"])

    def test_tc_015_10_punctuation_is_dropped(self):
        """TC-015-10: punctuation never becomes a word or sticks to one."""
        words = tokenize("Re:Zero — เกิดใหม่!")

        self.assertEqual(words[:2], ["re", "zero"])
        self.assertIn("เกิด", words)
        for word in words:
            self.assertTrue(word.strip() and all(c not in ":—!" for c in word), word)


class TitleTokensTests(TestCase):
    def test_tc_015_03_create_and_rename_update_title_tokens(self):
        """TC-015-03: title_tokens follow the title on create, save() and PATCH."""
        writer = create_writer()
        novel = create_novel(writer, title="Dark Night")
        self.assertEqual(novel.title_tokens, ["dark", "night"])

        novel.title = "ระบบเวทมนตร์"
        novel.save(update_fields=["title"])
        novel.refresh_from_db()
        self.assertEqual(novel.title_tokens, ["ระบบ", "เวทมนตร์"])

        client = APIClient()
        client.force_login(writer)
        response = client.patch(f"/api/v1/novels/{novel.id}/", {"title": "Magic Academy"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Novel.objects.get(pk=novel.pk).title_tokens, ["magic", "academy"])


class SearchApiTests(TestCase):
    def setUp(self):
        self.writer = create_writer()

    def search(self, **params):
        return APIClient().get(f"/api/v1/novels/?{urlencode(params)}")

    def test_tc_015_04_ranking(self):
        """TC-015-04: more words first, then same order and closer together."""
        create_novel(self.writer, title="Dark Night")
        create_novel(self.writer, title="Dark Magic Academy")
        create_novel(self.writer, title="Academy of Dark Arts and Magic")
        create_novel(self.writer, title="Sunny Day")

        response = self.search(q="dark magic academy")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(titles(response), ["Dark Magic Academy", "Academy of Dark Arts and Magic", "Dark Night"])
        self.assertEqual(response.json()["count"], 3)

    def test_tc_015_05_case_insensitive(self):
        """TC-015-05: q=DARK and q=dark give the same results."""
        create_novel(self.writer, title="Dark Night")
        create_novel(self.writer, title="DARKNESS falls")

        self.assertEqual(titles(self.search(q="DARK")), ["Dark Night"])
        self.assertEqual(titles(self.search(q="dark")), ["Dark Night"])

    def test_tc_015_06_query_and_tags_combine(self):
        """TC-015-06: q + tags → only novels matching both."""
        romance = Tag.objects.get(name="romance")
        both = create_novel(self.writer, title="Magic Love")
        both.tags.add(romance)
        create_novel(self.writer, title="Magic War")
        create_novel(self.writer, title="Sweet Love").tags.add(romance)

        self.assertEqual(titles(self.search(q="magic", tags="romance")), ["Magic Love"])

    def test_tc_015_07_hidden_novels_and_no_match(self):
        """TC-015-07: deleted / banned / site-banned writers' novels excluded; no match → 200 empty."""
        create_novel(self.writer, title="Magic Visible")
        create_novel(self.writer, title="Magic Deleted", state=ModerationState.DELETED)
        create_novel(self.writer, title="Magic Banned", state=ModerationState.BANNED)
        banned_writer = create_writer()
        create_novel(banned_writer, title="Magic Site-banned")
        Ban.objects.create(user=banned_writer, scope=BanScope.SITE)

        self.assertEqual(titles(self.search(q="magic")), ["Magic Visible"])
        empty = self.search(q="nothing here")
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["results"], [])

    def test_tc_015_08_thai_query_without_spaces(self):
        """TC-015-08: ระบบเวทมนตร์ finds "ระบบเวทมนตร์ไร้ขีดจำกัด"."""
        create_novel(self.writer, title="ระบบเวทมนตร์ไร้ขีดจำกัด")
        create_novel(self.writer, title="ดาบพิฆาตอสูร")

        self.assertEqual(titles(self.search(q="ระบบเวทมนตร์")), ["ระบบเวทมนตร์ไร้ขีดจำกัด"])

    def test_tc_015_09_empty_query_and_sort_rules(self):
        """TC-015-09: punctuation-only q = no search; relevance needs q; q ≤ 200 chars; q + sort=likes."""
        create_novel(self.writer, title="Magic Low", total_likes=1)
        create_novel(self.writer, title="Magic High", total_likes=9)
        create_novel(self.writer, title="Other", total_likes=5)

        self.assertEqual(len(titles(self.search(q=" ?! "))), 3)
        self.assertEqual(titles(self.search(q="magic", sort="likes")), ["Magic High", "Magic Low"])
        for params in ({"sort": "relevance"}, {"q": " ", "sort": "relevance"}, {"q": "a" * 201}):
            with self.subTest(params=params):
                response = self.search(**params)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
