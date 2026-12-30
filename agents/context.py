"""Tell the menu whether to show the agent desk."""
from .services import agents_of


def agent_flag(request):
    """True when the logged-in student is accredited for a candidate."""
    user = getattr(request, "user", None)
    return {"is_agent": bool(user) and agents_of(user).exists()}
