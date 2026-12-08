from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from accounts.tests.factories import create_user, create_writer
from moderation.models import BlockedEmail
from novels.models import Novel
from novels.tests.factories import create_novel


def e2e_login(*args):
    out = StringIO()
    call_command("e2e_login", *args, stdout=out)
    return out.getvalue().strip()


class E2ELoginCommandTests(TestCase):
    def test_session_key_signs_in_the_test_user(self):
        session_key = e2e_login("--email", "writer-1@e2e.test", "--role", "WRITER")

        client = APIClient()
        client.cookies["sessionid"] = session_key
        response = client.get("/api/v1/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "writer-1@e2e.test")
        self.assertEqual(response.json()["active_role"], "WRITER")

    def test_admin_flag_makes_an_e2e_admin(self):
        session_key = e2e_login("--email", "admin-1@e2e.test", "--admin")

        client = APIClient()
        client.cookies["sessionid"] = session_key

        self.assertTrue(client.get("/api/v1/me/").json()["is_admin"])
        self.assertEqual(client.get("/api/v1/admin/bans/").status_code, 200)

    def test_refuses_real_email_addresses(self):
        """Never usable to act as a real account."""
        create_user(email="someone@gmail.com")

        for email in ["someone@gmail.com", "x@e2e.test.evil.com", ""]:
            with self.subTest(email=email):
                with self.assertRaises(CommandError):
                    e2e_login("--email", email)

    def test_cleanup_removes_only_e2e_data(self):
        e2e_login("--email", "w@e2e.test", "--role", "WRITER")
        create_novel(User.objects.get(email="w@e2e.test"))
        BlockedEmail.objects.create(email="banned@e2e.test")
        real = create_writer(email="real@gmail.com")
        create_novel(real)

        e2e_login("--cleanup")

        self.assertFalse(User.objects.filter(email__endswith="@e2e.test").exists())
        self.assertFalse(BlockedEmail.objects.filter(email__endswith="@e2e.test").exists())
        self.assertEqual(list(Novel.objects.values_list("writer__email", flat=True)), ["real@gmail.com"])
