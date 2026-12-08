from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.tests.factories import create_user


class SetAdminCommandTests(TestCase):
    def test_tc_013_22_grant_and_remove_admin(self):
        """TC-013-22: `set_admin --email` makes an existing user an admin (email case ignored); --remove undoes it."""
        user = create_user(email="owner@gmail.com")
        out = StringIO()

        with self.assertLogs("security", level="INFO") as logs:
            call_command("set_admin", "--email", "Owner@Gmail.com", stdout=out)
        user.refresh_from_db()
        self.assertTrue(user.is_admin)
        self.assertIn(f"User {user.pk} is now an admin.", out.getvalue())
        self.assertTrue(any(f"admin_granted target_user_id={user.pk}" in line for line in logs.output))
        self.assertFalse(any("owner@gmail.com" in line.lower() for line in logs.output))

        call_command("set_admin", "--email", "owner@gmail.com", "--remove", stdout=StringIO())
        user.refresh_from_db()
        self.assertFalse(user.is_admin)

    def test_tc_013_22_unknown_email_fails_without_creating_a_user(self):
        """TC-013-22: no such user → error; nothing is created (the owner must sign in with Google first)."""
        with self.assertRaisesMessage(CommandError, "Sign in with Google once first"):
            call_command("set_admin", "--email", "nobody@gmail.com", stdout=StringIO())
