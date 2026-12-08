"""Interface other apps use for likes and comments (req_012)."""

from .models import Like


def is_liked(user, novel):
    """True / False for a signed-in user, None for a guest (NovelDetail.is_liked)."""
    if not (user and user.is_authenticated):
        return None
    return Like.objects.filter(user=user, novel=novel).exists()
