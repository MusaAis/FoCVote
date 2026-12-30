"""Tell templates which powers the visitor has, so menus show only usable links."""
from .permissions import user_is_sysadmin
from .services import membership


def powers(request):
    """Flags for the menu and buttons."""
    user = getattr(request, "user", None)
    if user is None:
        return {}
    seat = membership(user)
    return {"is_committee": seat is not None, "is_chair": bool(seat and seat.is_chair),
            "is_sysadmin": user_is_sysadmin(user)}
