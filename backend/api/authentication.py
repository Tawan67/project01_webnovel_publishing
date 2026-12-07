from rest_framework import authentication


class SessionAuthentication(authentication.SessionAuthentication):
    """Session auth (cookie set by django-allauth) that answers guests with 401, not 403.

    DRF only returns 401 when the auth class provides a WWW-Authenticate value;
    API_SPEC.md requires 401 NOT_AUTHENTICATED for guests.
    """

    def authenticate_header(self, request):
        return "Session"
