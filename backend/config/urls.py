"""Root URLs. API routes live in api/urls.py and are all versioned under /api/v1/ (req_014)."""

from django.contrib import admin
from django.urls import include, path

handler404 = "api.views.not_found"
handler500 = "api.views.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
]
