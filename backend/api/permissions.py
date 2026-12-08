"""Permissions shared by the domain apps. They raise the API_SPEC.md error codes directly."""

from rest_framework.permissions import BasePermission

from .exceptions import AdminRequired, NotOwner, WriterRoleRequired


class IsWriter(BasePermission):
    """Signed in with active_role = WRITER. Guests get 401, readers 403 WRITER_ROLE_REQUIRED."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False  # DRF turns this into 401 NOT_AUTHENTICATED
        if not request.user.is_writer():
            raise WriterRoleRequired()
        return True


class IsOwner(BasePermission):
    """The object's owner, as returned by `view.get_owner(obj)`. Others get 403 NOT_OWNER."""

    def has_object_permission(self, request, view, obj):
        if view.get_owner(obj) != request.user:
            raise NotOwner()
        return True


class IsAdmin(BasePermission):
    """`is_admin = true`. Guests get 401, everyone else 403 ADMIN_REQUIRED (req_013, req_017)."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if not request.user.is_admin:
            raise AdminRequired()
        return True
