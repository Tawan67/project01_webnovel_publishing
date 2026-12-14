"""Error format shared by every endpoint (API_SPEC.md → Errors):

    {"error": {"code": "...", "message": "...", "details": {...}}}
"""

import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.views import exception_handler as drf_exception_handler

from .security import log_security_event


class APIError(exceptions.APIException):
    """Base class for the error codes listed in API_SPEC.md.

    Subclasses set `status_code`, `default_code` (UPPER_CASE) and `default_detail`.
    """

    status_code = 400
    default_code = "ERROR"
    default_detail = "The request could not be completed."

    def __init__(self, message=None, details=None):
        super().__init__(detail=message or self.default_detail, code=self.default_code)
        self.details = details or {}


def _error_code(exc):
    if isinstance(exc, exceptions.ValidationError):
        return "VALIDATION_ERROR"
    if isinstance(exc, exceptions.AuthenticationFailed):
        return "NOT_AUTHENTICATED"
    # NotAuthenticated → NOT_AUTHENTICATED, PermissionDenied → PERMISSION_DENIED,
    # NotFound → NOT_FOUND, MethodNotAllowed → METHOD_NOT_ALLOWED, ...
    return str(exc.default_code).upper()


def exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unexpected error → Django's normal 500 handling

    if isinstance(exc, exceptions.ValidationError):
        message = "Invalid input."
        details = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
    elif isinstance(exc, exceptions.Throttled):
        message = "Too many requests. Try again later."
        details = {"retry_after": int(exc.wait or 0)}
    else:
        message = str(exc.detail)
        details = getattr(exc, "details", {})

    code = _error_code(exc)
    if response.status_code in (401, 403, 429):
        # OWASP A09: record every denied / throttled request.
        log_security_event(
            "access_denied" if response.status_code != 429 else "throttled",
            context.get("request"),
            level=logging.WARNING,
            status=response.status_code,
            code=code,
        )

    response.data = {"error": {"code": code, "message": message, "details": details}}
    return response


class WriterRoleRequired(APIError):
    status_code = 403
    default_code = "WRITER_ROLE_REQUIRED"
    default_detail = "Switch to the Writer role to do this."


class NotOwner(APIError):
    status_code = 403
    default_code = "NOT_OWNER"
    default_detail = "You are not the owner of this item."


class FileTooLarge(APIError):
    status_code = 413
    default_code = "FILE_TOO_LARGE"
    default_detail = "The file is too large."


class UnsupportedFileType(APIError):
    status_code = 415
    default_code = "UNSUPPORTED_FILE_TYPE"
    default_detail = "This file type is not supported."


class AdminRequired(APIError):
    status_code = 403
    default_code = "ADMIN_REQUIRED"
    default_detail = "Only admins can do this."


def _ban_details(expires_at):
    from rest_framework.fields import DateTimeField

    return {"expires_at": DateTimeField().to_representation(expires_at) if expires_at else None}


class AccountBanned(APIError):
    """Site-wide ban (req_013). `details.expires_at` is null for a permanent ban."""

    status_code = 403
    default_code = "ACCOUNT_BANNED"
    default_detail = "This account is banned."

    def __init__(self, expires_at=None):
        super().__init__(details=_ban_details(expires_at))


class NovelBannedForUser(APIError):
    """Per-novel ban (req_013). `details.expires_at` is null for a permanent ban."""

    status_code = 403
    default_code = "NOVEL_BANNED_FOR_USER"
    default_detail = "You are banned from this novel."

    def __init__(self, expires_at=None):
        super().__init__(details=_ban_details(expires_at))


class RestoreExpired(APIError):
    """req_029: more than 72 h since the novel / chapter was deleted. `details.restore_until`."""

    status_code = 409
    default_code = "RESTORE_EXPIRED"
    default_detail = "It is too late to restore this: deleted items can be restored for 3 days."

    def __init__(self, restore_until):
        from rest_framework.fields import DateTimeField

        super().__init__(details={"restore_until": DateTimeField().to_representation(restore_until)})


class TagCooldown(APIError):
    """req_020: the novel's tags were changed less than 7 days ago. `details.next_tag_change_at`."""

    status_code = 409
    default_code = "TAG_COOLDOWN"
    default_detail = "Tags can be changed again after the cooldown."

    def __init__(self, next_tag_change_at):
        from rest_framework.fields import DateTimeField

        super().__init__(details={"next_tag_change_at": DateTimeField().to_representation(next_tag_change_at)})


class ReportAlreadyOpen(APIError):
    """req_024: the user already has an OPEN report on this item."""

    status_code = 409
    default_code = "REPORT_ALREADY_OPEN"
    default_detail = "You already reported this. An admin will review it."


class ReportNotOpen(APIError):
    """req_024: the report was already resolved or dismissed."""

    status_code = 409
    default_code = "REPORT_NOT_OPEN"
    default_detail = "This report was already resolved or dismissed."
