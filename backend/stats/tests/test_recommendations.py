from datetime import UTC, datetime, timedelta
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.tests.factories import create_user, create_writer
from chapters.tests.factories import create_chapter
from novels.models import ContentRating, ModerationState, Novel
from novels.tests.factories import create_novel
from social.models import Like
from stats.jobs import recompute_recommendations
from stats.models import ChapterRead, RecommendationEntry
from stats.recommendations import recompute

NOW = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)
BASE = datetime(2026, 11, 1, 0, 0, tzinfo=UTC)


class RecommendedTests(TestCase):
    def setUp(self):
        self.writer = create_writer()
        self._users = []

    def novel(self, title, hours=0, **fields):
        """A visible novel with one published chapter, updated `hours` after BASE."""
        novel = create_novel(self.writer, title=title, last_published_at=BASE + timedelta(hours=hours), **fields)
        create_chapter(novel, 1)
        return novel

    def _user(self, i):
        while len(self._users) <= i:
            self._users.append(create_user())
        return self._users[i]

    def likes(self, novel, count, when=NOW - timedelta(days=1)):
        for i in range(count):
            like = Like.objects.create(user=self._user(i), novel=novel)
            Like.objects.filter(pk=like.pk).update(created_at=when)
        Novel.objects.filter(pk=novel.pk).update(total_likes=Like.objects.filter(novel=novel).count())

    def reads(self, novel, count, when=NOW - timedelta(days=1)):
        chapter = novel.chapters.first()
        ChapterRead.objects.bulk_create(
            ChapterRead(chapter=chapter, anonymous_id=f"{i:032x}", read_at=when) for i in range(count)
        )
        Novel.objects.filter(pk=novel.pk).update(total_reads=ChapterRead.objects.filter(chapter__novel=novel).count())

    def home(self, client=None):
        with mock.patch("django.utils.timezone.now", return_value=NOW):
            data = (client or APIClient()).get("/api/v1/home/").json()["recommended"]
        return {group: [n["title"] for n in novels] for group, novels in data.items()}

    def recompute(self):
        with mock.patch("django.utils.timezone.now", return_value=NOW):
            recompute()

    def test_tc_008_03_top_five_liked_then_top_five_read(self):
        """TC-008-03: most_liked = top 5 by 30-day likes; most_read = top 5 by reads excluding those 5."""
        novels = [self.novel(f"N{i}", hours=i) for i in range(12)]
        for i, novel in enumerate(novels):
            self.likes(novel, 12 - i)       # N0 has the most likes
            self.reads(novel, 100 + i)      # N11 has the most reads
        self.recompute()

        home = self.home()

        self.assertEqual(home["most_liked"], ["N0", "N1", "N2", "N3", "N4"])
        self.assertEqual(home["most_read"], ["N11", "N10", "N9", "N8", "N7"])

    def test_tc_008_04_no_novel_in_both_groups(self):
        """TC-008-04: #1 in likes and reads appears only in most_liked; most_read takes the next one."""
        top = self.novel("Top")
        second = self.novel("Second")
        self.likes(top, 5)
        self.reads(top, 50)
        self.reads(second, 10)
        self.recompute()

        home = self.home()

        self.assertEqual(home["most_liked"], ["Top"])
        self.assertEqual(home["most_read"], ["Second"])

    def test_tc_008_05_activity_older_than_30_days_is_not_in_the_window(self):
        """TC-008-05: likes / reads older than 30 days do not count in the window."""
        old = self.novel("Old fame", hours=5)
        fresh = self.novel("Fresh", hours=1)
        self.likes(old, 9, when=NOW - timedelta(days=31))
        self.likes(fresh, 1)
        self.recompute()

        liked = RecommendationEntry.objects.filter(group="MOST_LIKED").order_by("rank")

        # Fresh (1 like in the window) ranks above Old fame (9 likes, all outside it: all-time fill).
        self.assertEqual([(e.novel.title, e.score, e.in_window) for e in liked],
                         [("Fresh", 1, True), ("Old fame", 9, False)])

    def test_tc_008_06_group_filled_from_all_time_totals(self):
        """TC-008-06: only 3 novels active in 30 days → filled to 5 from all-time totals."""
        active = [self.novel(f"Active{i}") for i in range(3)]
        for novel in active:
            self.likes(novel, 1)
        for i, count in enumerate((7, 5, 3)):
            self.likes(self.novel(f"Classic{i}"), count, when=NOW - timedelta(days=90))
        self.novel("Never liked")
        self.recompute()

        liked = self.home()["most_liked"]

        self.assertEqual(liked[3:], ["Classic0", "Classic1"])
        self.assertEqual(set(liked[:3]), {"Active0", "Active1", "Active2"})
        self.assertNotIn("Never liked", liked)

    def test_tc_008_07_ties_go_to_the_most_recently_updated(self):
        """TC-008-07: equal score → the more recent last_published_at ranks higher."""
        older, newer = self.novel("Older", hours=1), self.novel("Newer", hours=2)
        self.likes(older, 3)
        self.likes(newer, 3)
        self.recompute()

        self.assertEqual(self.home()["most_liked"], ["Newer", "Older"])

    def test_tc_008_08_hidden_and_adult_novels_are_excluded(self):
        """TC-008-08: banned / deleted excluded; 18+ only for users who confirmed age."""
        banned, deleted = self.novel("Banned"), self.novel("Deleted")
        adult, general = self.novel("Adult", rating=ContentRating.ADULT_18), self.novel("General")
        for novel in (banned, deleted, adult, general):
            self.likes(novel, 2)
        self.recompute()
        Novel.objects.filter(pk=banned.pk).update(state=ModerationState.BANNED)  # after the snapshot
        Novel.objects.filter(pk=deleted.pk).update(state=ModerationState.DELETED)
        confirmed = APIClient()
        confirmed.force_login(create_user(age_confirmed=True))
        unconfirmed = APIClient()
        unconfirmed.force_login(create_user())

        self.assertEqual(sorted(self.home()["most_liked"]), ["General"])
        self.assertEqual(sorted(self.home(unconfirmed)["most_liked"]), ["General"])
        self.assertEqual(sorted(self.home(confirmed)["most_liked"]), ["Adult", "General"])

    def test_tc_008_09_home_changes_only_after_recompute(self):
        """TC-008-09: new likes after recompute() do not change /home/ until the next recompute()."""
        first, second = self.novel("First"), self.novel("Second")
        self.likes(first, 1)
        self.recompute()
        self.likes(second, 3)

        self.assertEqual(self.home()["most_liked"], ["First"])
        self.recompute()
        self.assertEqual(self.home()["most_liked"], ["Second", "First"])

    def test_recompute_job_is_registered_hourly(self):
        from api.jobs import discover

        job = discover()["stats.jobs.recompute_recommendations"]

        self.assertEqual(job.every, timedelta(hours=1))
        self.novel("Liked")
        self.assertEqual(recompute_recommendations(), 0)


class LikedRecentlyUpdatedTests(TestCase):
    def test_tc_008_02_only_liked_novels_newest_first(self):
        """TC-008-02: liked_recently_updated has only the user's liked novels, newest update first; max 10."""
        writer, user = create_writer(), create_user()
        liked = [create_novel(writer, title=f"L{i}", last_published_at=BASE + timedelta(hours=i)) for i in range(12)]
        create_novel(writer, title="Not liked", last_published_at=BASE + timedelta(days=9))
        hidden = create_novel(writer, title="Hidden", last_published_at=BASE + timedelta(days=9),
                              state=ModerationState.BANNED)
        for novel in [*liked, hidden]:
            Like.objects.create(user=user, novel=novel)
        client = APIClient()
        client.force_login(user)

        titles = [n["title"] for n in client.get("/api/v1/home/").json()["liked_recently_updated"]]

        self.assertEqual(titles, [f"L{i}" for i in range(11, 1, -1)])
        self.assertIsNone(APIClient().get("/api/v1/home/").json()["liked_recently_updated"])
