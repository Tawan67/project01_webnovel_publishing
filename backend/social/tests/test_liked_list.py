"""GET /me/likes/ — Liked novels list (req_021)."""

from datetime import datetime, timedelta, timezone as dt_timezone

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from moderation.models import Ban, BanScope
from novels.models import ModerationState
from novels.tests.factories import create_novel
from social.models import Like

T0 = datetime(2026, 12, 1, tzinfo=dt_timezone.utc)
URL = "/api/v1/me/likes/"


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


def titles(response):
    return [n["title"] for n in response.json()["results"]]


class LikedListTests(TestCase):
    def setUp(self):
        self.reader = create_user()
        self.writer = create_writer()

    def like(self, novel, user=None):
        Like.objects.create(user=user or self.reader, novel=novel)

    def test_tc_021_01_only_liked_novels_most_recently_updated_first(self):
        """TC-021-01: only the user's liked novels, latest chapter first (no chapter yet → last)."""
        old = create_novel(self.writer, title="Old", last_published_at=T0)
        new = create_novel(self.writer, title="New", last_published_at=T0 + timedelta(days=1))
        no_chapter = create_novel(self.writer, title="No chapter")
        for novel in (old, no_chapter, new):
            self.like(novel)
        self.like(create_novel(self.writer, title="Liked by someone else"), user=create_user())
        create_novel(self.writer, title="Not liked")

        response = client_for(self.reader).get(URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(titles(response), ["New", "Old", "No chapter"])
        self.assertEqual(response.json()["count"], 3)
        self.assertIn("cover_url", response.json()["results"][0])  # NovelCard

    def test_tc_021_02_unliked_or_banned_novel_disappears(self):
        """TC-021-02: unlike a novel / the novel is banned / its writer is site-banned → gone from the list."""
        unliked = create_novel(self.writer, title="Unliked")
        banned = create_novel(self.writer, title="Banned")
        banned_writer = create_writer()
        hidden_writer_novel = create_novel(banned_writer, title="Site-banned writer")
        kept = create_novel(self.writer, title="Kept")
        client = client_for(self.reader)
        for novel in (unliked, banned, hidden_writer_novel, kept):
            client.put(f"/api/v1/novels/{novel.id}/like/")
        self.assertEqual(len(titles(client.get(URL))), 4)

        client.delete(f"/api/v1/novels/{unliked.id}/like/")
        banned.state = ModerationState.BANNED
        banned.save()
        Ban.objects.create(user=banned_writer, scope=BanScope.SITE)

        self.assertEqual(titles(client.get(URL)), ["Kept"])

    def test_tc_021_03_guest_gets_401(self):
        """TC-021-03: guest → 401 NOT_AUTHENTICATED."""
        response = APIClient().get(URL)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "NOT_AUTHENTICATED")
