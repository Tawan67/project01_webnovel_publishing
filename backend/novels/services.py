"""Interface other apps use for novels (req_014)."""

from django.db.models import Count, F, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from api.exceptions import RestoreExpired

from moderation.services import site_banned_user_ids

from .models import RESTORE_WINDOW, ModerationState, Novel


def visible_novels():
    """Novels readers can see: ACTIVE, and the writer has no active site-wide ban (req_013)."""
    return Novel.objects.filter(state=ModerationState.ACTIVE).exclude(writer__in=site_banned_user_ids())


def writer_stats(writer):
    """Writer info page (req_016): how many visible novels `writer` has and their likes in total."""
    totals = visible_novels().filter(writer=writer).aggregate(novel_count=Count("id"), total_likes=Sum("total_likes"))
    return {"novel_count": totals["novel_count"], "total_likes": totals["total_likes"] or 0}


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
def novel_for_moderation(pk, include_deleted=False):
    """Any novel, whoever wrote it. Deleted ones only with include_deleted. Otherwise 404."""
    novels = Novel.objects.all() if include_deleted else Novel.objects.exclude(state=ModerationState.DELETED)
    return get_object_or_404(novels, pk=pk)


def set_novel_state(novel, state):
    novel.state = state
    novel.save(update_fields=["state", "updated_at"])


# Delete & restore (req_029) — shared by novels and chapters (both have state / deleted_at / deleted_by).
def soft_delete(item, by_user):
    """Hide a novel / chapter. Only the owner's own deletions can be restored later."""
    item.state = ModerationState.DELETED
    item.deleted_at = timezone.now()
    item.deleted_by = by_user
    item.save(update_fields=["state", "deleted_at", "deleted_by", "updated_at"])


def restore_until(item):
    return item.deleted_at + RESTORE_WINDOW


def restorable(items, owner):
    """Of `items` (a queryset), the ones `owner` deleted that can still be restored."""
    return items.filter(
        state=ModerationState.DELETED, deleted_by=owner, deleted_at__gt=timezone.now() - RESTORE_WINDOW
    )


def restore(item, owner):
    """Undo the owner's deletion. 404 if there is nothing the owner can restore; 409 after 72 h."""
    if item.state != ModerationState.DELETED or item.deleted_at is None or item.deleted_by_id != owner.pk:
        raise Http404
    if timezone.now() >= restore_until(item):
        raise RestoreExpired(restore_until(item))
    item.state = ModerationState.ACTIVE
    item.deleted_at = None
    item.deleted_by = None
    item.save(update_fields=["state", "deleted_at", "deleted_by", "updated_at"])
    return item


# Reports (req_024) — used by the moderation app.
def novels_by_ids(ids):
    """{id: Novel} in any state (admin report queue)."""
    return Novel.objects.in_bulk(ids)


def banned_novels():
    """Novels an admin banned (not deleted), most recently changed first: the admin Unban list."""
    return Novel.objects.filter(state=ModerationState.BANNED).select_related("writer").order_by("-updated_at", "-id")
