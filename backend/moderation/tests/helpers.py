"""Shared helpers for moderation tests."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from moderation.models import Ban, BanScope, BlockedEmail


def client_for(user):
    client = APIClient()
    client.force_login(user)
    return client


def ban(user, scope=BanScope.SITE, novel=None, days=None, **fields):
    """Create a ban directly (as the API would), including the blocked email for SITE bans."""
    now = fields.pop("created_at", timezone.now())
    created = Ban.objects.create(
        user=user, scope=scope, novel=novel, created_at=now,
        expires_at=now + timedelta(days=days) if days else None, **fields,
    )
    if scope == BanScope.SITE:
        BlockedEmail.objects.update_or_create(email=user.email.lower(), defaults={"expires_at": created.expires_at})
    return created
