"""Anonymous viewer id for guests: the `anon_id` cookie (API_SPEC.md → Authentication; req_008, req_019).

The id is random (uuid4 hex), HttpOnly, and set only when a view asks for it. Anything in the cookie
that is not 32 lowercase hex characters is replaced, never stored.
"""

import re
import uuid

from django.conf import settings

COOKIE_NAME = "anon_id"
COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # one year
_VALID = re.compile(r"^[0-9a-f]{32}$")


def anon_id(request):
    """The visitor's id: from the cookie, or a new one that AnonymousIdMiddleware will set."""
    request = getattr(request, "_request", request)  # DRF Request → the HttpRequest the middleware sees
    if not hasattr(request, "_anon_id"):
        value = request.COOKIES.get(COOKIE_NAME, "")
        if _VALID.match(value):
            request._anon_id, request._anon_id_is_new = value, False
        else:
            request._anon_id, request._anon_id_is_new = uuid.uuid4().hex, True
    return request._anon_id


def existing_anon_id(request):
    """The visitor's id only if the cookie already holds a valid one; never creates a new id (no cookie is set)."""
    request = getattr(request, "_request", request)
    value = request.COOKIES.get(COOKIE_NAME, "")
    return value if _VALID.match(value) else None


class AnonymousIdMiddleware:
    """Sets the `anon_id` cookie when a view created a new id for this request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(request, "_anon_id_is_new", False):
            response.set_cookie(
                COOKIE_NAME,
                request._anon_id,
                max_age=COOKIE_MAX_AGE,
                httponly=True,
                samesite="Lax",
                secure=settings.SESSION_COOKIE_SECURE,
            )
        return response
