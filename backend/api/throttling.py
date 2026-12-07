"""Rate limits (req_028, OWASP A06). Rates are in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]."""

from rest_framework import throttling

from .security import client_ip


class _ClientIpMixin:
    def get_ident(self, request):
        # Behind nginx REMOTE_ADDR is nginx itself; use the real client address instead.
        return client_ip(request)


class AnonRateThrottle(_ClientIpMixin, throttling.AnonRateThrottle):
    """Guests: per client IP."""


class UserRateThrottle(_ClientIpMixin, throttling.UserRateThrottle):
    """Signed-in users: per user id."""
