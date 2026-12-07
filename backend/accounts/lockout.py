"""Brute-force protection for the Django admin password login (req_028, OWASP A07).

Counts failed password logins per client IP in the shared cache. After MAX_FAILURES within
LOCKOUT_SECONDS the IP is locked out of /admin/login/ until the window ends.
"""

from django.core.cache import cache

from api.security import client_ip

MAX_FAILURES = 5
LOCKOUT_SECONDS = 15 * 60


def _key(request):
    return f"admin-login-failures:{client_ip(request)}"


def is_locked_out(request):
    return cache.get(_key(request), 0) >= MAX_FAILURES


def record_failure(request):
    key = _key(request)
    cache.add(key, 0, LOCKOUT_SECONDS)  # starts the window on the first failure
    try:
        cache.incr(key)
    except ValueError:  # expired between add() and incr()
        cache.set(key, 1, LOCKOUT_SECONDS)


def reset(request):
    cache.delete(_key(request))
