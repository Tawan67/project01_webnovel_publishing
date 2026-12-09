"""Interface other apps use to record reads and visits (req_008, req_019)."""

from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.utils import timezone

from novels.services import add_to_counter

from .models import ChapterRead, SiteVisit
from .visitors import anon_id, existing_anon_id

SITE_TIMEZONE = ZoneInfo("Asia/Bangkok")  # days are counted in UTC+7 (Global conventions)
READ_WINDOW = timedelta(hours=24)


def _viewer(request):
    """(user, anonymous_id) for the person making the request."""
    user = request.user if request.user.is_authenticated else None
    return user, anon_id(request)


def record_chapter_read(request, chapter):
    """Count one read of a published chapter, at most once per viewer per chapter per 24 h.

    Returns True if a read was recorded.
    """
    user, anonymous_id = _viewer(request)
    now = timezone.now()
    recent = ChapterRead.objects.filter(chapter=chapter, read_at__gt=now - READ_WINDOW)
    recent = recent.filter(user=user) if user else recent.filter(user__isnull=True, anonymous_id=anonymous_id)
    if recent.exists():
        return False
    with transaction.atomic():
        ChapterRead.objects.create(
            chapter=chapter, user=user, anonymous_id="" if user else anonymous_id, read_at=now
        )
        add_to_counter(chapter.novel_id, "total_reads", 1)
    return True


def read_chapter_ids(request, novel):
    """Ids of the chapters of `novel` this viewer has opened before (req_007 "✓ Read" mark).

    Signed-in users by account, guests by an existing `anon_id` cookie (none yet → nothing read).
    """
    reads = ChapterRead.objects.filter(chapter__novel=novel)
    if request.user.is_authenticated:
        reads = reads.filter(user=request.user)
    else:
        anonymous_id = existing_anon_id(request)
        if anonymous_id is None:
            return set()
        reads = reads.filter(user__isnull=True, anonymous_id=anonymous_id)
    return set(reads.values_list("chapter_id", flat=True).distinct())


def record_site_visit(request):
    """One SiteVisit per visitor per UTC+7 day. Returns True if this is the first visit today."""
    user, anonymous_id = _viewer(request)
    now = timezone.now()
    try:
        with transaction.atomic():
            _, created = SiteVisit.objects.get_or_create(
                anonymous_id=anonymous_id,
                visit_date=now.astimezone(SITE_TIMEZONE).date(),
                defaults={"user": user, "first_seen_at": now},
            )
    except IntegrityError:  # the same visitor's parallel request won the race
        return False
    return created
