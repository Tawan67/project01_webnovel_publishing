from django.conf import settings
from django.db import models
from django.utils import timezone


class ChapterRead(models.Model):
    """One read = one viewer opening a published chapter, at most once per 24 h (req_008).

    A viewer is the signed-in `user`, or `anonymous_id` (the `anon_id` cookie) for guests.
    """

    chapter = models.ForeignKey("chapters.Chapter", on_delete=models.CASCADE, related_name="reads")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="chapter_reads")
    anonymous_id = models.CharField(max_length=32, blank=True)
    read_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=["chapter", "user", "read_at"]),
            models.Index(fields=["chapter", "anonymous_id", "read_at"]),
            models.Index(fields=["read_at"]),
        ]

    def __str__(self):
        return f"Read of chapter {self.chapter_id} at {self.read_at:%Y-%m-%d %H:%M}"


class SiteVisit(models.Model):
    """One row per visitor (`anon_id` cookie) per day in UTC+7 (req_019; recorded from Phase 3)."""

    anonymous_id = models.CharField(max_length=32)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="site_visits")
    visit_date = models.DateField()
    first_seen_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["anonymous_id", "visit_date"], name="unique_visit_per_visitor_day"),
        ]
        indexes = [models.Index(fields=["visit_date"])]

    def __str__(self):
        return f"Visit {self.anonymous_id[:8]} on {self.visit_date}"


class RecommendationGroup(models.TextChoices):
    MOST_LIKED = "MOST_LIKED", "Most liked"
    MOST_READ = "MOST_READ", "Most read"


class RecommendationEntry(models.Model):
    """Hourly snapshot of the Recommended ranking (req_008), rebuilt by `recompute()`.

    Each group keeps more candidates than it shows, so Home can still show 5 after skipping novels
    that were hidden since the snapshot or are 18+ for a viewer who has not confirmed age.
    `in_window`: ranked by the last 30 days (True) or filled from all-time totals (False).
    """

    group = models.CharField(max_length=20, choices=RecommendationGroup.choices)
    rank = models.PositiveIntegerField()
    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, related_name="+")
    score = models.PositiveIntegerField()
    in_window = models.BooleanField()
    computed_at = models.DateTimeField()

    class Meta:
        ordering = ["group", "rank"]
        constraints = [models.UniqueConstraint(fields=["group", "rank"], name="unique_rank_per_group")]

    def __str__(self):
        return f"{self.group} #{self.rank}: novel {self.novel_id}"
