"""Interface other apps use to read chapters (req_014: no reaching into internals)."""

from novels.models import ModerationState

from .models import ChapterStatus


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
