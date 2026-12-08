import logging

from django.contrib.auth import logout
from rest_framework import authentication

from .security import log_security_event


class SessionAuthentication(authentication.SessionAuthentication):
    """Session auth (cookie set by django-allauth) that answers guests with 401, not 403.

    DRF only returns 401 when the auth class provides a WWW-Authenticate value;
    API_SPEC.md requires 401 NOT_AUTHENTICATED for guests.

    A user with an active site-wide ban is signed out on their next API request and gets
    403 ACCOUNT_BANNED with `details.expires_at` (req_013).
    """

    def authenticate_header(self, request):
        return "Session"

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            # Imported here: DRF loads this class while rest_framework.views (used by .exceptions) loads.
            from moderation.services import active_site_ban

            from .exceptions import AccountBanned

            ban = active_site_ban(result[0])
            if ban is not None:
                # request._request: reading request.user here would re-enter authenticate().
                log_security_event("banned_session_ended", request._request, level=logging.WARNING, ban_id=ban.pk)
                logout(request._request)
                raise AccountBanned(ban.expires_at)
        return result
