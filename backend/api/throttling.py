"""Rate limits (req_028, OWASP A06). Rates are in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]."""

from rest_framework import throttling
from rest_framework.permissions import SAFE_METHODS

from .security import client_ip


class _ClientIpMixin:
    def get_ident(self, request):
        # Behind nginx REMOTE_ADDR is nginx itself; use the real client address instead.
        return client_ip(request)


class AnonRateThrottle(_ClientIpMixin, throttling.AnonRateThrottle):
    """Guests: per client IP."""


class UserRateThrottle(_ClientIpMixin, throttling.UserRateThrottle):
    """Signed-in users: per user id."""


class WriteRateThrottle(_ClientIpMixin, throttling.SimpleRateThrottle):
    """Extra, stricter limit on one kind of write (e.g. posting comments), per user.

    A view opts in with `write_throttle_scope = "<rate name>"`; reads (GET / HEAD / OPTIONS) are never
    counted. The rate comes from DEFAULT_THROTTLE_RATES[<rate name>].
    """

    def __init__(self):
        pass  # the scope (and so the rate) is only known per view, in allow_request

    def allow_request(self, request, view):
        self.scope = getattr(view, "write_throttle_scope", None)
        if not self.scope or request.method in SAFE_METHODS:
            return True
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        ident = request.user.pk if request.user and request.user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}
