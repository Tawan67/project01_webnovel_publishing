"""django-allauth hooks for Google sign-in (req_002)."""

import logging

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.providers.base import AuthError
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme
from rest_framework.fields import DateTimeField

from moderation.services import active_site_ban, is_email_blocked

from api.security import log_security_event

SIGN_IN_ERROR_URL = "/signin?error={code}"
BANNED_URL = "/banned?until={until}"
EMAIL_BLOCKED_URL = "/banned?reason=email_blocked"


def is_relative_path(url):
    """True only for a path on this site, e.g. "/novels/12" (not "//evil.com" or "https://...")."""
    if not url or not url.startswith("/") or url.startswith("//") or "\\" in url:
        return False
    return url_has_allowed_host_and_scheme(url, allowed_hosts=None)


class AccountAdapter(DefaultAccountAdapter):
    def is_safe_url(self, url):
        # API_SPEC.md: `next` must be a relative path on this site, otherwise "/".
        return is_relative_path(url)


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """req_013: a site-banned account cannot sign in; a blocklisted email cannot sign up."""
        email = (sociallogin.user.email or "").lower()
        user = sociallogin.user if sociallogin.is_existing else (
            get_user_model().objects.filter(email__iexact=email).first() if email else None
        )
        if user is not None:
            ban = active_site_ban(user)
            if ban is not None:
                until = DateTimeField().to_representation(ban.expires_at) if ban.expires_at else "permanent"
                log_security_event("login_blocked", request, level=logging.WARNING, reason="site_ban", ban_id=ban.pk)
                raise ImmediateHttpResponse(HttpResponseRedirect(BANNED_URL.format(until=until)))
        elif is_email_blocked(email):
            log_security_event("login_blocked", request, level=logging.WARNING, reason="email_blocked")
            raise ImmediateHttpResponse(HttpResponseRedirect(EMAIL_BLOCKED_URL))
        super().pre_social_login(request, sociallogin)

    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        profile = sociallogin.account.extra_data or {}
        name = profile.get("name") or user.email.split("@")[0]
        user.display_name = name[:100]
        user.avatar_url = (profile.get("picture") or "")[:500]
        return user

    def on_authentication_error(self, request, provider, error=None, exception=None, extra_context=None):
        # Send the browser back to the SPA instead of allauth's HTML error page.
        code = "cancelled" if error == AuthError.CANCELLED else "failed"
        log_security_event(
            "login_failed", request, level=logging.WARNING, provider=getattr(provider, "id", provider), reason=code
        )
        raise ImmediateHttpResponse(HttpResponseRedirect(SIGN_IN_ERROR_URL.format(code=code)))
