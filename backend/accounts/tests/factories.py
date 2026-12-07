"""Plain helper functions that create test data (see CLAUDE.md → Testing)."""

from itertools import count

from accounts.models import Role, User

_seq = count(1)


def create_user(email=None, **fields):
    n = next(_seq)
    fields.setdefault("display_name", f"User {n}")
    return User.objects.create_user(email=email or f"user{n}@example.com", **fields)


def create_writer(**fields):
    return create_user(active_role=Role.WRITER, **fields)


def create_admin(**fields):
    return create_user(is_admin=True, **fields)
