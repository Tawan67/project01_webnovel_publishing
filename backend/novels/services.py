"""Interface other apps use for novels (req_014)."""

from django.db.models import F
from django.shortcuts import get_object_or_404

from moderation.services import site_banned_user_ids

from .models import ModerationState, Novel


def visible_novels():
    """Novels readers can see: ACTIVE, and the writer has no active site-wide ban (req_013)."""
    return Novel.objects.filter(state=ModerationState.ACTIVE).exclude(writer__in=site_banned_user_ids())


def recently_updated(limit):
    """Active novels with at least one published chapter, newest update first (req_008)."""
    return (
        visible_novels()
        .filter(last_published_at__isnull=False)
        .select_related("writer")
        .prefetch_related("tags")
        .order_by("-last_published_at", "-id")[:limit]
    )


def mark_published(novel, when):
    """A chapter of `novel` was published at `when`."""
    Novel.objects.filter(pk=novel.pk).update(last_published_at=when)


def add_to_counter(novel_id, field, delta):
    """Atomically change a cached counter (`total_reads` / `total_likes`) of a novel."""
    if field not in ("total_reads", "total_likes"):
        raise ValueError(field)
    Novel.objects.filter(pk=novel_id).update(**{field: F(field) + delta})


# Admin moderation (req_013) — used by the moderation app.
def novel_for_moderation(pk):
    """Any novel that is not deleted (ACTIVE or BANNED), whoever wrote it. Otherwise 404."""
    return get_object_or_404(Novel.objects.exclude(state=ModerationState.DELETED), pk=pk)


def set_novel_state(novel, state):
    novel.state = state
    novel.save(update_fields=["state", "updated_at"])
