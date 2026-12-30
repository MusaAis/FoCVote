"""Record logins and failed logins."""
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from .services import log


@receiver(user_logged_in)
def logged_in(sender, request, user, **kwargs):
    """A successful login."""
    log(request, "sysadmin_login" if user.role == "sysadmin" else "login", user=user)


@receiver(user_login_failed)
def login_failed(sender, credentials, request=None, **kwargs):
    """A wrong password. Only the username is kept."""
    if request:
        log(request, "login failed", str(credentials.get("username", "")))
