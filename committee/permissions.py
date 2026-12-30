"""One decorator per power. Every protected view uses one of these."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .services import membership


def user_is_sysadmin(user):
    """The technical account."""
    return user.is_authenticated and user.is_active and user.role == "sysadmin"


def user_is_committee(user):
    """Chair or member."""
    return membership(user) is not None


def user_is_chair(user):
    """The one active chair."""
    seat = membership(user)
    return bool(seat and seat.is_chair)


def _guard(test, refused=None):
    """Build a decorator: visitors go to login, others without the power get 403."""
    def decorator(view):
        """Wrap one view."""
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            """Check the power before the view runs."""
            if not test(request.user):
                if refused and request.method == "POST":
                    # Imported here because results imports accounts, which imports this file.
                    from results.services import log
                    log(request, refused, request.path)
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return login_required(wrapper)
    return decorator


sysadmin_required = _guard(user_is_sysadmin)
committee_required = _guard(user_is_committee)
chair_required = _guard(user_is_chair, refused="forbidden_poll_action")
