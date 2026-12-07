"""Interface other apps use to read chapters (req_014: no reaching into internals)."""

from novels.models import ModerationState

from .models import ChapterStatus


def published_chapters(novel):
    """Chapters readers can see: PUBLISHED and not banned / deleted, ordered by position."""
    return novel.chapters.filter(status=ChapterStatus.PUBLISHED, state=ModerationState.ACTIVE)


def all_active_chapters(novel):
    """Every chapter the owner manages (incl. DRAFT / SCHEDULED), ordered by position."""
    return novel.chapters.filter(state=ModerationState.ACTIVE)
