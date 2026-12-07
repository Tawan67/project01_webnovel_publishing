from django.contrib.admin.apps import AdminConfig


class SecureAdminConfig(AdminConfig):
    """Replaces django.contrib.admin in INSTALLED_APPS so admin.site is the locked-down site (req_028).

    Kept out of accounts/apps.py: Django refuses a module that declares two AppConfig classes.
    """

    default_site = "accounts.admin_site.SecureAdminSite"
