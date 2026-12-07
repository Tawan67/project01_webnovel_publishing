"""Interface other apps use for novels (req_014)."""

from .models import ModerationState, Novel


def visible_novels():
    return Novel.objects.filter(state=ModerationState.ACTIVE)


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
