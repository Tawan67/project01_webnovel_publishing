"""Interface other apps use to read chapters (req_014: no reaching into internals)."""

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from moderation.services import site_banned_user_ids
from novels.models import ModerationState

from .models import Chapter, ChapterStatus


def published_chapters(novel):
    """Chapters readers can see: PUBLISHED and not banned / deleted, ordered by position."""
    return novel.chapters.filter(status=ChapterStatus.PUBLISHED, state=ModerationState.ACTIVE)


def all_active_chapters(novel):
    """Every chapter the owner manages (incl. DRAFT / SCHEDULED), ordered by position."""
    return novel.chapters.filter(state=ModerationState.ACTIVE)


def neighbours(chapter):
    """(previous, next) published chapters around `chapter`, skipping hidden ones (req_006)."""
    visible = published_chapters(chapter.novel)
    previous = visible.filter(position__lt=chapter.position).order_by("-position").first()
    next_ = visible.filter(position__gt=chapter.position).order_by("position").first()
    return previous, next_


def next_position(novel):
    """Position for a new chapter. Counts every row (also deleted ones): (novel, position) is unique."""
    last = novel.chapters.order_by("-position").values_list("position", flat=True).first()
    return (last or 0) + 1


def batch_chapters(batch):
    """A Mode 2 batch's chapters in the order shown in the preview (= publishing order)."""
    return batch.chapters.filter(state=ModerationState.ACTIVE).order_by("position")


def draft_and_scheduled_counts(novel_ids):
    """{novel_id: (draft_count, scheduled_count)} for the writer dashboard (req_017).
    Drafts still in a Mode 2 preview are not counted: they are not saved drafts yet (req_023)."""
    rows = (
        Chapter.objects.filter(novel_id__in=novel_ids, state=ModerationState.ACTIVE)
        .values("novel_id")
        .annotate(
            drafts=Count("id", filter=Q(status=ChapterStatus.DRAFT, batch__isnull=True)),
            scheduled=Count("id", filter=Q(status=ChapterStatus.SCHEDULED)),
        )
    )
    return {row["novel_id"]: (row["drafts"], row["scheduled"]) for row in rows}


def readable_chapter_or_404(pk):
    """A chapter readers can open: published, not hidden, in a visible novel. Otherwise 404."""
    chapters = Chapter.objects.select_related("novel").exclude(novel__writer__in=site_banned_user_ids())
    return get_object_or_404(
        chapters,
        pk=pk,
        status=ChapterStatus.PUBLISHED,
        state=ModerationState.ACTIVE,
        novel__state=ModerationState.ACTIVE,
    )


# Admin moderation (req_013) — used by the moderation app.
def chapter_for_moderation(pk, include_deleted=False):
    """Any chapter, in any novel. Deleted ones only with include_deleted. Otherwise 404."""
    chapters = Chapter.objects.all() if include_deleted else Chapter.objects.exclude(state=ModerationState.DELETED)
    return get_object_or_404(chapters, pk=pk)


def set_chapter_state(chapter, state):
    chapter.state = state
    chapter.save(update_fields=["state", "updated_at"])


# Reports (req_024) — used by the moderation app.
def chapters_by_ids(ids):
    """{id: Chapter} in any state, with its novel loaded (admin report queue). Text not loaded."""
    return Chapter.objects.select_related("novel").defer("content_html").in_bulk(ids)


def banned_chapters():
    """Chapters an admin banned (not deleted), most recently changed first: the admin Unban list."""
    return (Chapter.objects.filter(state=ModerationState.BANNED).select_related("novel__writer")
            .order_by("-updated_at", "-id"))
