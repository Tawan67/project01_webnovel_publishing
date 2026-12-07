"""Security helpers shared by all apps (req_028, OWASP A09)."""

import logging

security_log = logging.getLogger("security")


def client_ip(request):
    """Client address. nginx overwrites X-Real-IP with the real peer address (frontend/nginx.conf),
    and the backend is reachable only through nginx, so the header can be trusted."""
    meta = getattr(request, "META", {})
    return meta.get("HTTP_X_REAL_IP") or meta.get("REMOTE_ADDR") or "-"


def log_security_event(event, request=None, level=logging.INFO, **fields):
    """One line per event: `event key=value ...`. Never pass emails, tokens or cookies."""
    data = {}
    if request is not None:
        user = getattr(request, "user", None)
        data["user_id"] = user.pk if user is not None and user.is_authenticated else "-"
        data["ip"] = client_ip(request)
        data["method"] = request.method
        data["path"] = request.path
    data.update(fields)
    security_log.log(level, "%s %s", event, " ".join(f"{k}={v}" for k, v in data.items()))
