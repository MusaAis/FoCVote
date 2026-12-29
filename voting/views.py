"""Voter pages: dashboard, ballot, review, confirmation."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from elections.models import Election

from . import services
from .models import VoteStatus


@login_required
def dashboard(request):
    """Elections with this voter's status."""
    if request.user.role != "voter":
        raise PermissionDenied
    voted = set(VoteStatus.objects.filter(user=request.user).values_list("election_id", flat=True))
    elections = list(Election.objects.exclude(status="draft").order_by("-start_time"))
    for e in elections:
        e.voted = e.pk in voted
        now = timezone.now()
        e.early = e.status == "open" and now < e.start_time
        e.ended = e.status == "open" and now >= e.end_time
        e.can_vote = e.status == "open" and not (e.voted or e.early or e.ended)
    return render(request, "voting/dashboard.html", {"elections": elections})


@never_cache
@login_required
def ballot(request, pk):
    """Choose, review, then confirm. Choices travel in the form, not the session."""
    election = get_object_or_404(Election, pk=pk)
    try:
        services.check_can_vote(request.user, election)
        positions = list(election.positions.prefetch_related("candidates"))
        choices = {}
        for p in positions:
            picked = request.POST.get(f"p{p.pk}", "")
            p.picked = next((c for c in p.candidates.all() if str(c.pk) == picked), None)
            choices[p.pk] = p.picked.pk if p.picked else None
        step = request.POST.get("step")
        if step == "confirm":
            receipt = services.cast_vote(request.user, pk, choices)
            return render(request, "voting/done.html", {"receipt": receipt})
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect("voting:dashboard")
    template = "voting/review.html" if step == "review" else "voting/ballot.html"
    return render(request, template, {"election": election, "positions": positions})
