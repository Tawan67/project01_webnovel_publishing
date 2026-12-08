"""RecommendationService (req_008): "Recommended" on Home.

1. Most liked: the 5 novels with the most likes in the last 30 days.
2. Most read: the 5 novels with the most reads in the last 30 days, skipping the ones in (1).
- If fewer than 5 novels have activity in the window, the group is filled from all-time totals
  (novels with at least one like / read). Ties: the most recently updated novel first.
- Only visible novels with a published chapter; 18+ novels only for viewers who confirmed age.
- recompute() runs every hour (stats/jobs.py); Home reads the snapshot, never the live counts.
"""

from datetime import timedelta

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from novels.models import ContentRating
from novels.services import visible_novels
from social.services import likes_per_novel

from .models import ChapterRead, RecommendationEntry, RecommendationGroup

WINDOW = timedelta(days=30)
GROUP_SIZE = 5
CANDIDATES = 30  # kept per group in the snapshot


def _reads_per_novel(since, novel_ids):
    rows = (ChapterRead.objects.filter(read_at__gte=since, chapter__novel_id__in=novel_ids)
            .values("chapter__novel_id").annotate(n=Count("id")))
    return {row["chapter__novel_id"]: row["n"] for row in rows}


def _ranking(novels, in_window, all_time):
    """[(novel_id, score, in_window)]: window activity first, then all-time fill; ties → newest update."""
    def newest_first(novel):
        return (-novel["last_published_at"].timestamp(), -novel["id"])

    active = sorted((n for n in novels if in_window.get(n["id"])),
                    key=lambda n: (-in_window[n["id"]], *newest_first(n)))
    fill = sorted((n for n in novels if not in_window.get(n["id"]) and all_time(n) > 0),
                  key=lambda n: (-all_time(n), *newest_first(n)))
    ranked = [(n["id"], in_window[n["id"]], True) for n in active]
    ranked += [(n["id"], all_time(n), False) for n in fill]
    return ranked[:CANDIDATES]


@transaction.atomic
def recompute(now=None):
    """Rebuild the snapshot. Returns the number of entries written."""
    now = now or timezone.now()
    since = now - WINDOW
    novels = list(visible_novels().filter(last_published_at__isnull=False)
                  .values("id", "last_published_at", "total_likes", "total_reads"))
    ids = [n["id"] for n in novels]
    groups = {
        RecommendationGroup.MOST_LIKED: _ranking(novels, likes_per_novel(since, ids), lambda n: n["total_likes"]),
        RecommendationGroup.MOST_READ: _ranking(novels, _reads_per_novel(since, ids), lambda n: n["total_reads"]),
    }
    entries = [
        RecommendationEntry(group=group, rank=rank, novel_id=novel_id, score=score, in_window=window, computed_at=now)
        for group, ranked in groups.items()
        for rank, (novel_id, score, window) in enumerate(ranked, start=1)
    ]
    RecommendationEntry.objects.all().delete()
    RecommendationEntry.objects.bulk_create(entries)
    return len(entries)


def home_recommendations(user):
    """{"most_liked": [Novel], "most_read": [Novel]} from the last snapshot, for this viewer."""
    entries = list(RecommendationEntry.objects.all())
    novels = visible_novels().filter(id__in={e.novel_id for e in entries})
    if not (user and user.is_authenticated and user.age_confirmed):
        novels = novels.exclude(rating=ContentRating.ADULT_18)
    by_id = {n.id: n for n in novels.select_related("writer").prefetch_related("tags")}

    def pick(group, skip=()):
        chosen = [by_id[e.novel_id] for e in entries if e.group == group and e.novel_id in by_id
                  and e.novel_id not in skip]
        return chosen[:GROUP_SIZE]

    most_liked = pick(RecommendationGroup.MOST_LIKED)
    most_read = pick(RecommendationGroup.MOST_READ, skip={n.id for n in most_liked})
    return {"most_liked": most_liked, "most_read": most_read}
