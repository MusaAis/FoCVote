"""Committee pages for elections. Rules live in services.py."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.views import form_page
from committee.permissions import chair_required, committee_required
from agents.models import Agent
from results.services import log, turnout

from . import forms, services
from .models import Candidate, Election, Position

KINDS = {"election": (Election, forms.ElectionForm),
         "position": (Position, forms.PositionForm),
         "candidate": (Candidate, forms.CandidateForm)}


def election_of(item):
    """The election that owns any of the three kinds."""
    if isinstance(item, Candidate):
        return item.position.election
    return item.election if isinstance(item, Position) else item


@committee_required
def election_list(request):
    """All elections."""
    return render(request, "elections/list.html",
                  {"elections": Election.objects.order_by("-start_time")
                   .prefetch_related("positions__candidates")})


@committee_required
def detail(request, pk):
    """One election with its positions and candidates."""
    election = get_object_or_404(Election, pk=pk)
    positions = list(election.positions.prefetch_related("candidates"))
    agents = dict(Agent.objects.filter(candidate__position__election=election)
                  .values_list("candidate_id", "reg_no"))
    for position in positions:
        position.people = list(position.candidates.all())
        for person in position.people:
            person.agent_reg = agents.get(person.pk)
    stats = None if election.status == "draft" else turnout(election)
    return render(request, "elections/detail.html", {
        "election": election, "positions": positions, "stats": stats,
        "total": sum(len(p.people) for p in positions)})


@committee_required
def edit(request, kind, pk=None, parent=None):
    """Add (with parent) or change (with pk) while the election is a draft."""
    model, form_class = KINDS[kind]
    if pk:
        item = get_object_or_404(model, pk=pk)
    elif kind == "position":
        item = Position(election=get_object_or_404(Election, pk=parent))
    elif kind == "candidate":
        item = Candidate(position=get_object_or_404(Position, pk=parent))
    else:
        item = Election()
    if pk or parent:
        services.require_draft(election_of(item))
    form = form_class(request.POST or None, request.FILES or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect("elections:detail", election_of(item).pk)
    return form_page(request, form, f"{'Edit' if pk else 'Add'} {kind}", "Save")


@committee_required
def delete(request, kind, pk):
    """Confirm, then delete while the election is a draft."""
    item = get_object_or_404(KINDS[kind][0], pk=pk)
    election = election_of(item)
    services.require_draft(election)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Deleted.")
        if kind == "election":
            return redirect("elections:list")
        return redirect("elections:detail", election.pk)
    return form_page(request, None, f"Delete this {kind}?", "Delete",
                     note=getattr(item, "title", None) or item.full_name)


@chair_required
@require_POST
def poll(request, pk, action):
    """Open or close voting."""
    get_object_or_404(Election, pk=pk)
    try:
        {"open": services.open_polls, "close": services.close_polls}[action](pk)
        log(request, f"poll {action}", f"election {pk}")
        messages.success(request, "Polls opened." if action == "open" else "Polls closed.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("elections:detail", pk)


@committee_required
def add_election(request):
    """Create a draft election and, optionally, its candidates in one go."""
    post, files = request.POST or None, request.FILES or None
    form = forms.ElectionForm(post, files)
    rows = forms.CandidateRows(post, files, prefix="c")
    if post and all([form.is_valid(), rows.is_valid()]):
        election = services.create_election(form, rows)
        messages.success(request, "Election saved as a draft.")
        return redirect("elections:detail", election.pk)
    return render(request, "elections/add.html", {"form": form, "rows": rows})
