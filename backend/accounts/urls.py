# Routes for this app. Included under /api/v1/ by api/urls.py.
from allauth.socialaccount.providers.google.provider import GoogleProvider
from allauth.socialaccount.providers.oauth2.urls import default_urlpatterns
from django.urls import include, path

from . import views

urlpatterns = [
    path("auth/csrf/", views.CsrfView.as_view(), name="auth-csrf"),
    path("auth/logout/", views.LogoutView.as_view(), name="auth-logout"),
    # Only Google's login + callback from allauth (no password login / sign-up pages):
    #   auth/google/login/           → redirect to Google
    #   auth/google/login/callback/  → Google redirects back here
    path("auth/", include(default_urlpatterns(GoogleProvider))),
    path("me/", views.MeView.as_view(), name="me"),
    path("me/role/", views.RoleView.as_view(), name="me-role"),
    path("writers/<int:pk>/", views.WriterView.as_view(), name="writer-detail"),
]
