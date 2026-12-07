from django.apps import AppConfig


class ApiConfig(AppConfig):
    """Shared API layer: /api/v1/ routing, error format, pagination, authentication."""

    name = "api"
