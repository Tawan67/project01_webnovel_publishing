"""Log sign-in / sign-out events (req_028, OWASP A09). No emails or credentials are logged."""

import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from api.security import log_security_event

from . import lockout


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    log_security_event("login", request, user_id=user.pk)
    if request is not None:
        lockout.reset(request)


@receiver(user_logged_out)
def log_logout(sender, request, user, **kwargs):
    log_security_event("logout", request, user_id=getattr(user, "pk", "-"))


@receiver(user_login_failed)
def log_login_failed(sender, credentials, request=None, **kwargs):
    # Only the Django admin uses passwords, so every failure here is an admin login attempt.
    log_security_event("login_failed", request, level=logging.WARNING)
    if request is not None:
        lockout.record_failure(request)
