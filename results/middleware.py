"""Record the committee's changes."""
from committee.permissions import user_is_committee

from .services import log


class CommitteeAudit:
    """Log each successful change made on a committee page."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        path = request.path
        # Agents, poll control and publishing log themselves, only when they really happen.
        if (request.method == "POST" and path.startswith("/committee/") and response.status_code == 302
                and user_is_committee(request.user)
                and not path.startswith("/committee/agents/")
                and not path.endswith(("/open/", "/close/"))):
            log(request, "committee change", path)
        return response
