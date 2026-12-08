"""Interface other apps use for bans (req_013). Everything here works without the job runner:
a ban or a blocked email stops counting the moment its `expires_at` passes."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from api.exceptions import NovelBannedForUser
from api.security import log_security_event

from .models import Ban, BanScope, BlockedEmail


def _longest(bans):
    """The ban that ends last (a permanent one wins), or None."""
    bans = list(bans)
    if not bans:
        return None
    permanent = [ban for ban in bans if ban.expires_at is None]
    return permanent[0] if permanent else max(bans, key=lambda ban: ban.expires_at)


def site_banned_user_ids():
    """Subquery of users with an active SITE ban: their novels, chapters and comments are hidden."""
    return Ban.objects.active().filter(scope=BanScope.SITE).values("user_id")


def active_site_ban(user):
    if not (user and user.is_authenticated):
        return None
    return _longest(Ban.objects.active().filter(user=user, scope=BanScope.SITE))


def active_site_bans(user_ids):
    """{user_id: the active SITE ban that ends last} for the given users (admin user list, req_017)."""
    bans = {}
    for ban in Ban.objects.active().filter(scope=BanScope.SITE, user_id__in=user_ids):
        bans.setdefault(ban.user_id, []).append(ban)
    return {user_id: _longest(user_bans) for user_id, user_bans in bans.items()}


def active_novel_ban(user, novel):
    if not (user and user.is_authenticated):
        return None
    return _longest(Ban.objects.active().filter(user=user, scope=BanScope.NOVEL, novel=novel))


def check_novel_access(user, novel):
    """Raise 403 NOVEL_BANNED_FOR_USER if `user` is banned from `novel` (reading and writing)."""
    ban = active_novel_ban(user, novel)
    if ban is not None:
        raise NovelBannedForUser(ban.expires_at)


def is_email_blocked(email):
    blocked = BlockedEmail.objects.filter(email__iexact=email or "").first()
    return bool(blocked and blocked.is_active())


def sync_blocked_email(user):
    """BlockedEmail mirrors the user's active SITE bans: until the longest one ends, or removed."""
    email = user.email.lower()
    longest = _longest(Ban.objects.active().filter(user=user, scope=BanScope.SITE))
    if longest is None:
        BlockedEmail.objects.filter(email__iexact=email).delete()
    else:
        BlockedEmail.objects.update_or_create(email=email, defaults={"expires_at": longest.expires_at})


@transaction.atomic
def create_ban(request, user, scope, novel=None, reason="", duration_days=None):
    now = timezone.now()
    ban = Ban.objects.create(
        user=user, scope=scope, novel=novel, reason=reason, created_by=request.user, created_at=now,
        expires_at=now + timedelta(days=duration_days) if duration_days else None,
    )
    if scope == BanScope.SITE:
        sync_blocked_email(user)  # the session ends on the user's next request (api/authentication.py)
    log_security_event("ban_created", request, ban_id=ban.pk, target_user_id=user.pk, scope=scope,
                       novel_id=getattr(novel, "pk", "-"), days=duration_days or "permanent")
    return ban


@transaction.atomic
def lift_ban(request, ban):
    if ban.lifted_at is None:
        ban.lifted_at = timezone.now()
        ban.lifted_by = request.user
        ban.save(update_fields=["lifted_at", "lifted_by"])
        if ban.scope == BanScope.SITE:
            sync_blocked_email(ban.user)
        log_security_event("ban_lifted", request, ban_id=ban.pk, target_user_id=ban.user_id)
    return ban


def expire_blocked_emails(now=None):
    """Delete blocklist rows whose ban has ended. Returns how many were removed."""
    deleted, _ = BlockedEmail.objects.filter(expires_at__lte=now or timezone.now()).delete()
    return deleted
