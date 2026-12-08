"""Give or take away admin rights: `python manage.py set_admin --email you@gmail.com [--remove]`.

Admin is a flag (`is_admin`), not a role, and cannot be set through the API (req_013, req_028 A01).
The user must have signed in with Google once, so the account is linked to their Google login.
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from api.security import log_security_event


class Command(BaseCommand):
    help = "Make an existing user an admin of the site (or remove it with --remove)."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--remove", action="store_true", help="take admin rights away instead")

    def handle(self, *args, email, remove, **options):
        user = get_user_model().objects.filter(email__iexact=email.strip()).first()
        if user is None:
            raise CommandError("No user with that email. Sign in with Google once first, then run this again.")
        user.is_admin = not remove
        user.save(update_fields=["is_admin"])
        log_security_event("admin_removed" if remove else "admin_granted", None, target_user_id=user.pk)
        self.stdout.write(f"User {user.pk} is {'no longer' if remove else 'now'} an admin.")
