"""Role checks for views."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def admin_required(view):
    """Send visitors to login; give other roles a 403."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        """Check the role before running the view."""
        if request.user.role != "admin":
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return login_required(wrapper)
