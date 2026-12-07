"""Everything under /api/v1/. Each domain app owns its own urls.py (req_014)."""

from django.urls import include, path

from .views import HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("", include("accounts.urls")),
    path("", include("novels.urls")),
    path("", include("chapters.urls")),
    path("", include("social.urls")),
    path("", include("moderation.urls")),
    path("", include("stats.urls")),
]
