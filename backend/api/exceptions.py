"""Error format shared by every endpoint (API_SPEC.md → Errors):

    {"error": {"code": "...", "message": "...", "details": {...}}}
"""

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.views import exception_handler as drf_exception_handler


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
    else:
        message = str(exc.detail)
        details = getattr(exc, "details", {})

    response.data = {"error": {"code": _error_code(exc), "message": message, "details": details}}
    return response


class WriterRoleRequired(APIError):
    status_code = 403
    default_code = "WRITER_ROLE_REQUIRED"
    default_detail = "Switch to the Writer role to do this."


class NotOwner(APIError):
    status_code = 403
    default_code = "NOT_OWNER"
    default_detail = "You are not the owner of this item."
