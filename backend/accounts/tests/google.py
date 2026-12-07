"""Fake Google sign-in for tests. Never calls Google (CLAUDE.md → Testing)."""

from unittest.mock import patch
from urllib.parse import parse_qs, quote, urlsplit

from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from django.test import override_settings

LOGIN_URL = "/api/v1/auth/google/login/"
CALLBACK_URL = "/api/v1/auth/google/login/callback/"

fake_google_app = override_settings(
    SOCIALACCOUNT_PROVIDERS={
        "google": {
            "APP": {"client_id": "test-client-id", "secret": "test-secret"},
            "SCOPE": ["profile", "email"],
        }
    }
)


def google_profile(sub="1001", email="reader@gmail.com", name="New Reader"):
    """The user info Google would return (OpenID Connect claims)."""
    return {
        "sub": sub,
        "email": email,
        "email_verified": True,
        "name": name,
        "picture": f"https://lh3.googleusercontent.com/a/{sub}",
    }


def start_google_login(client, next_url=None):
    url = LOGIN_URL if next_url is None else f"{LOGIN_URL}?next={quote(next_url, safe='')}"
    return client.get(url)


def google_sign_in(client, profile, next_url=None):
    """Run login → Google → callback with a faked Google response; returns the callback response."""
    return finish_google_login(client, start_google_login(client, next_url), profile)


def finish_google_login(client, start_response, profile):
    """Second half of google_sign_in: Google redirects back to the callback (faked)."""
    state = parse_qs(urlsplit(start_response["Location"]).query)["state"][0]

    def fake_complete_login(adapter, request, app, token, **kwargs):
        return adapter.get_provider().sociallogin_from_response(request, profile)

    with (
        patch.object(
            GoogleOAuth2Adapter,
            "get_access_token_data",
            return_value={"access_token": "fake-token", "expires_in": 3600},
        ),
        patch.object(GoogleOAuth2Adapter, "complete_login", autospec=True, side_effect=fake_complete_login),
    ):
        return client.get(CALLBACK_URL, {"code": "fake-code", "state": state})
