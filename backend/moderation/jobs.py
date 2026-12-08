"""Background jobs of the moderation app (see api/jobs.py for the rules)."""

from datetime import timedelta

from api.jobs import job

from .services import expire_blocked_emails


@job(every=timedelta(minutes=1))
def expire_bans():
    """TC-013-11: remove blocked emails whose SITE ban has ended.

    Bans themselves need no update: Ban.objects.active() already ignores expired ones.
    """
    return expire_blocked_emails()
