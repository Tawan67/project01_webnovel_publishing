"""Interface other apps use for likes and comments (req_012)."""

from django.db.models import Count

from .models import Like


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
