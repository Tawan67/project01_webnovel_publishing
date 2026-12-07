from urllib.parse import parse_qs, urlsplit

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Role, User
from accounts.tests.factories import create_user
from accounts.tests.google import CALLBACK_URL, fake_google_app, google_profile, google_sign_in, start_google_login


@fake_google_app
class GoogleLoginStartTests(TestCase):
    def test_tc_002_01_login_redirects_to_google(self):
        """TC-002-01: GET /auth/google/login/?next=/novels/12 → 302 to Google's authorization URL."""
        response = start_google_login(APIClient(), "/novels/12")

        self.assertEqual(response.status_code, 302)
        location = urlsplit(response["Location"])
        self.assertEqual(f"{location.scheme}://{location.netloc}", "https://accounts.google.com")
        query = parse_qs(location.query)
        self.assertEqual(query["client_id"], ["test-client-id"])
        self.assertEqual(query["redirect_uri"], [f"http://testserver{CALLBACK_URL}"])
        self.assertIn("state", query)


@fake_google_app
class GoogleCallbackTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_tc_002_02_new_email_creates_reader_without_password(self):
        """TC-002-02: callback for a new email creates a READER with that email and no usable password."""
        google_sign_in(self.client, google_profile(email="new.reader@gmail.com", name="New Reader"))

        user = User.objects.get(email="new.reader@gmail.com")
        self.assertEqual(user.active_role, Role.READER)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.display_name, "New Reader")
        self.assertEqual(user.avatar_url, "https://lh3.googleusercontent.com/a/1001")

    def test_tc_002_02_new_user_is_signed_in(self):
        """TC-002-02: after the callback the new user is signed in."""
        google_sign_in(self.client, google_profile(email="new.reader@gmail.com"))

        response = self.client.get("/api/v1/me/")
        self.assertEqual(response.json()["email"], "new.reader@gmail.com")

    def test_tc_002_03_returning_google_user_signs_into_same_account(self):
        """TC-002-03: signing in again with the same Google account → same user, no duplicate."""
        profile = google_profile(sub="2002", email="back@gmail.com")
        google_sign_in(self.client, profile)
        first_id = User.objects.get(email="back@gmail.com").id
        self.client.post("/api/v1/auth/logout/")

        google_sign_in(self.client, profile)

        self.assertEqual(User.objects.filter(email="back@gmail.com").count(), 1)
        self.assertEqual(self.client.get("/api/v1/me/").json()["id"], first_id)

    def test_tc_002_03_existing_email_without_google_link_signs_into_it(self):
        """TC-002-03: an existing account with the same email (e.g. made by an admin) is reused."""
        existing = create_user(email="admin.made@gmail.com")

        google_sign_in(self.client, google_profile(sub="3003", email="admin.made@gmail.com"))

        self.assertEqual(User.objects.filter(email="admin.made@gmail.com").count(), 1)
        self.assertEqual(self.client.get("/api/v1/me/").json()["id"], existing.id)

    def test_tc_002_04_redirects_back_to_next(self):
        """TC-002-04: login started with next=/novels/12 → callback redirects to /novels/12."""
        response = google_sign_in(self.client, google_profile(), next_url="/novels/12")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/novels/12")

    def test_tc_002_05_external_next_redirects_home(self):
        """TC-002-05: next pointing to another site → redirect to / (no open redirect)."""
        for next_url in ["https://evil.example.com", "//evil.example.com", "http://testserver/novels/12"]:
            with self.subTest(next_url=next_url):
                client = APIClient()

                response = google_sign_in(client, google_profile(), next_url=next_url)

                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], "/")

    def test_cancelled_google_sign_in_redirects_to_signin_page(self):
        """User presses Cancel at Google → back to the SPA sign-in page, nobody signed in."""
        start = start_google_login(self.client, "/novels/12")
        state = parse_qs(urlsplit(start["Location"]).query)["state"][0]

        response = self.client.get(CALLBACK_URL, {"error": "access_denied", "state": state})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/signin?error=cancelled")
        self.assertEqual(User.objects.count(), 0)

    def test_callback_without_valid_state_redirects_to_signin_page(self):
        """A forged / expired callback is rejected without creating a user."""
        response = self.client.get(CALLBACK_URL, {"code": "x", "state": "forged"})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/signin?error=failed")
        self.assertEqual(User.objects.count(), 0)


class NoPasswordAuthTests(TestCase):
    def test_tc_002_09_password_login_and_signup_urls_do_not_exist(self):
        """TC-002-09: password login / sign-up / reset URLs return 404."""
        client = APIClient()
        for url in [
            "/accounts/login/",
            "/accounts/signup/",
            "/accounts/password/reset/",
            "/api/v1/auth/login/",
            "/api/v1/auth/signup/",
            "/api/v1/auth/password/reset/",
        ]:
            for method in ["get", "post"]:
                with self.subTest(url=url, method=method):
                    self.assertEqual(getattr(client, method)(url).status_code, 404)
