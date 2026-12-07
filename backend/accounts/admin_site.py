import logging

from django.contrib.admin import AdminSite
from django.http import HttpResponse

from api.security import log_security_event

from .lockout import is_locked_out


class SecureAdminSite(AdminSite):
    """Django admin with a login lockout after repeated failed passwords (req_028, A07)."""

    def login(self, request, extra_context=None):
        if request.method == "POST" and is_locked_out(request):
            log_security_event("admin_login_locked", request, level=logging.WARNING)
            return HttpResponse(
                "Too many failed sign-in attempts. Try again later.", status=429, content_type="text/plain"
            )
        return super().login(request, extra_context)
