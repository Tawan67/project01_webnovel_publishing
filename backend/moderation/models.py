from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class BanScope(models.TextChoices):
    SITE = "SITE", "Site-wide"
    NOVEL = "NOVEL", "One novel"


class BanQuerySet(models.QuerySet):
    def active(self, now=None):
        """Not lifted and not expired. Expiry needs no job: a ban stops counting the moment it ends."""
        now = now or timezone.now()
        return self.filter(lifted_at__isnull=True).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))


class Ban(models.Model):
    """Per-novel or site-wide ban of a user (req_013). `expires_at = null` = permanent."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bans")
    scope = models.CharField(max_length=10, choices=BanScope.choices)
    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, null=True, blank=True, related_name="bans")
    reason = models.CharField(max_length=500, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   related_name="bans_issued")
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    lifted_at = models.DateTimeField(null=True, blank=True)
    lifted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="bans_lifted")

    objects = BanQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "scope", "lifted_at", "expires_at"])]
        constraints = [
            models.CheckConstraint(
                condition=(Q(scope=BanScope.SITE, novel__isnull=True) | Q(scope=BanScope.NOVEL, novel__isnull=False)),
                name="ban_novel_matches_scope",
            ),
        ]

    def __str__(self):
        return f"{self.scope} ban of user {self.user_id}"

    def is_active(self, now=None):
        now = now or timezone.now()
        return self.lifted_at is None and (self.expires_at is None or self.expires_at > now)

    def is_permanent(self):
        return self.expires_at is None


class BlockedEmail(models.Model):
    """Email of a site-banned account; Google sign-up with it is rejected (req_013).

    `expires_at` follows the user's longest active SITE ban (null = permanent), so the block also
    ends on time without the job runner; `expire_bans()` only deletes rows that have expired.
    """

    email = models.EmailField(unique=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

    def is_active(self, now=None):
        now = now or timezone.now()
        return self.expires_at is None or self.expires_at > now
