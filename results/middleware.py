"""Record the administrator's changes."""
from .services import log


class AdminAudit:
    """Log each successful change made on an admin page."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        path = request.path
        # Agents, poll control and publishing log themselves, only when they really happen.
        if (request.method == "POST" and path.startswith("/manage/") and response.status_code == 302
                and getattr(request.user, "role", "") == "admin"
                and not path.startswith("/manage/agents/")
                and not path.endswith(("/open/", "/close/"))):
            log(request, "admin change", path)
        return response
