"""Interface other apps use for likes and comments (req_012)."""

from django.db.models import Count
from django.http import Http404

from chapters.services import readable_chapter_or_404
from moderation.services import site_banned_user_ids

from .models import Comment, Like


def is_liked(user, novel):
    """True / False for a signed-in user, None for a guest (NovelDetail.is_liked)."""
    if not (user and user.is_authenticated):
        return None
    return Like.objects.filter(user=user, novel=novel).exists()


def liked_novel_ids(user):
    """Subquery: ids of the novels `user` likes (Home "Liked novels recently updated", req_008)."""
    return Like.objects.filter(user=user).values("novel_id")


def likes_per_novel(since, novel_ids):
    """{novel_id: likes given at or after `since`} for the given novels (Recommended, req_008)."""
    rows = (Like.objects.filter(created_at__gte=since, novel_id__in=novel_ids)
            .values("novel_id").annotate(n=Count("id")))
    return {row["novel_id"]: row["n"] for row in rows}


# Reports (req_024) — used by the moderation app.
def visible_comment(pk):
    """The comment as readers see it on a chapter page (not deleted, author not site-banned, chapter
    readable), or None."""
    comment = (Comment.objects.filter(pk=pk, is_deleted=False)
               .exclude(user__in=site_banned_user_ids()).first())
    if comment is None:
        return None
    try:
        readable_chapter_or_404(comment.chapter_id)
    except Http404:
        return None
    return comment


def comments_by_ids(ids):
    """{id: Comment} including deleted ones, with author and chapter / novel loaded (admin report queue)."""
    return Comment.objects.select_related("user", "chapter").defer("chapter__content_html").in_bulk(ids)
