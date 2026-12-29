"""Voter pages. Casting a ballot arrives in Phase 4."""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone

from elections.models import Election


@login_required
def dashboard(request):
    """Elections a voter can see as open right now."""
    if request.user.role != "voter":
        raise PermissionDenied
    now = timezone.now()
    elections = Election.objects.filter(
        status=Election.Status.OPEN, start_time__lte=now, end_time__gt=now
    ).prefetch_related("positions__candidates")
    return render(request, "voting/dashboard.html", {"elections": elections})
