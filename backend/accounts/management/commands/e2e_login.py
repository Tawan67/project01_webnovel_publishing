"""Sign in a throwaway E2E test user without Google (CLAUDE.md: E2E tests mock Google sign-in).

    python manage.py e2e_login --email writer-1@e2e.test --role WRITER   → prints a session key
    python manage.py e2e_login --email admin-1@e2e.test --admin          → same, for an admin (moderation tests)
    python manage.py e2e_login --cleanup                                 → deletes all @e2e.test data

Not reachable over HTTP: it runs only where you already have a shell in the backend container.
Only @e2e.test addresses are accepted, so it can never be used to act as a real account.
"""

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Role
from chapters.models import ChapterImage
from moderation.models import BlockedEmail
from novels.models import Novel

E2E_DOMAIN = "@e2e.test"


class Command(BaseCommand):
    help = "Create / sign in an @e2e.test user and print its session key (E2E tests only)."

    def add_arguments(self, parser):
        parser.add_argument("--email")
        parser.add_argument("--role", choices=[Role.READER, Role.WRITER], default=Role.READER)
        parser.add_argument("--name", default="E2E User")
        parser.add_argument("--admin", action="store_true", help="Make the @e2e.test user an admin.")
        parser.add_argument("--cleanup", action="store_true", help="Delete every @e2e.test user and their novels.")

    def handle(self, *args, email=None, role, name, cleanup, admin=False, **options):
        users = get_user_model().objects
        if cleanup:
            test_users = users.filter(email__endswith=E2E_DOMAIN)
            # Uploaded files are not removed with their rows, so delete them first (req_010, req_011).
            for novel in Novel.objects.filter(writer__in=test_users).exclude(cover=""):
                novel.cover.delete(save=False)
            for image in ChapterImage.objects.filter(uploader__in=test_users):
                image.image.delete(save=False)
            novels, _ = Novel.objects.filter(writer__in=test_users).delete()
            deleted, _ = test_users.delete()
            BlockedEmail.objects.filter(email__endswith=E2E_DOMAIN).delete()  # left by site-ban tests
            self.stdout.write(f"deleted {deleted} e2e users ({novels} novel rows)")
            return

        if not email or not email.lower().endswith(E2E_DOMAIN):
            raise CommandError(f"--email must end with {E2E_DOMAIN}")
        user, _ = users.get_or_create(email=email.lower(), defaults={"display_name": name})
        if user.active_role != role:
            user.switch_role(role)
        if admin and not user.is_admin:
            user.is_admin = True
            user.save(update_fields=["is_admin"])

        session = SessionStore()
        session[SESSION_KEY] = str(user.pk)
        session[BACKEND_SESSION_KEY] = settings.AUTHENTICATION_BACKENDS[-1]  # allauth, as for Google sign-in
        session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        session.create()
        self.stdout.write(session.session_key)
