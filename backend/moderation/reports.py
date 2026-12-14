"""Reports (req_024): users report a novel, chapter or comment; admins review them.

Kept apart from services.py because it reads novels / chapters / comments, whose services import
moderation.services (a module-level import here would be circular).
"""

from django.db import IntegrityError, transaction
from django.http import Http404

from api.exceptions import ReportAlreadyOpen
from chapters.services import chapters_by_ids, readable_chapter_or_404
from novels.models import ModerationState
from novels.services import novels_by_ids, visible_novels
from social.services import comments_by_ids, visible_comment

from .models import Report, ReportStatus, ReportTarget

PREVIEW_LENGTH = 120


def is_reportable(target_type, target_id):
    """True if a reader can see the target now. Hidden and unknown targets look the same (no leak)."""
    if target_type == ReportTarget.NOVEL:
        return visible_novels().filter(pk=target_id).exists()
    if target_type == ReportTarget.CHAPTER:
        try:
            readable_chapter_or_404(target_id)
        except Http404:
            return False
        return True
    return visible_comment(target_id) is not None


def create_report(reporter, target_type, target_id, reason):
    if Report.objects.filter(reporter=reporter, target_type=target_type, target_id=target_id,
                             status=ReportStatus.OPEN).exists():
        raise ReportAlreadyOpen()
    try:
        with transaction.atomic():
            return Report.objects.create(reporter=reporter, target_type=target_type, target_id=target_id,
                                         reason=reason)
    except IntegrityError:  # the same report sent twice at once: the unique constraint decides
        raise ReportAlreadyOpen() from None


def _short(text):
    text = " ".join(text.split())
    return text if len(text) <= PREVIEW_LENGTH else text[:PREVIEW_LENGTH - 1] + "…"


def _novel_info(novel):
    return {"preview": novel.title, "state": novel.state, "link": {"novel_id": novel.pk, "chapter_id": None}}


def _chapter_info(chapter):
    return {"preview": f"{chapter.title} ({chapter.novel.title})", "state": chapter.state,
            "link": {"novel_id": chapter.novel_id, "chapter_id": chapter.pk}}


def _comment_info(comment):
    chapter = comment.chapter
    return {
        "preview": _short(f"{comment.user.display_name}: {comment.body}") + f" — {chapter.title}",
        "state": ModerationState.DELETED if comment.is_deleted else ModerationState.ACTIVE,
        "link": {"novel_id": chapter.novel_id, "chapter_id": chapter.pk},
    }


GONE = {"preview": "(no longer exists)", "state": ModerationState.DELETED,
        "link": {"novel_id": None, "chapter_id": None}}


def target_info(reports):
    """{(target_type, target_id): {preview, state, link}} for a page of reports, in 3 queries at most."""
    ids = {kind: set() for kind in ReportTarget.values}
    for report in reports:
        ids[report.target_type].add(report.target_id)
    info = {}
    for kind, load, describe in (
        (ReportTarget.NOVEL, novels_by_ids, _novel_info),
        (ReportTarget.CHAPTER, chapters_by_ids, _chapter_info),
        (ReportTarget.COMMENT, comments_by_ids, _comment_info),
    ):
        if ids[kind]:
            for pk, obj in load(ids[kind]).items():
                info[(kind, pk)] = describe(obj)
    return {(r.target_type, r.target_id): info.get((r.target_type, r.target_id), GONE) for r in reports}
