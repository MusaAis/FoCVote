"""The agent desk, and the committee's page for accrediting agents."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import VoterList
from committee.permissions import committee_required
from elections.models import Candidate, Election
from results.services import log, tally, turnout

from . import services
from .models import Agent, Report, SignOff


@login_required
def desk(request):
    """Everything an agent may watch and do, one block per assignment."""
    mine = list(services.agents_of(request.user).order_by("-candidate__position__election__start_time"))
    if not mine:
        raise PermissionDenied
    for agent in mine:
        election = agent.candidate.position.election
        agent.election = election
        agent.stats = turnout(election)
        agent.reports = Report.objects.filter(
            election=election, candidate=agent.candidate).order_by("-created_at")
        agent.signed = SignOff.objects.filter(election=election, candidate=agent.candidate).first()
        if election.status in ("closed", "published"):
            position = agent.candidate.position.title
            agent.count = [row for row in tally(election) if row[0] == position]
    return render(request, "agents/desk.html", {"agents": mine})


def own_agent(request, pk):
    """An agent may only act under their own accreditation."""
    return get_object_or_404(services.agents_of(request.user), pk=pk)


@login_required
@require_POST
def report(request, pk):
    """File a complaint."""
    agent = own_agent(request, pk)
    try:
        services.file_report(agent, request.user, request.POST.get("text", ""))
        log(request, "agent report", f"election {agent.candidate.position.election_id}")
        messages.success(request, "Report sent to the committee.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("agents:desk")


@login_required
@require_POST
def sign(request, pk):
    """Accept or dispute the count."""
    agent = own_agent(request, pk)
    choice = request.POST.get("choice")
    try:
        if choice not in ("accept", "dispute"):
            raise ValidationError("Choose accept or dispute.")
        services.sign_off(agent, request.user, choice == "accept", request.POST.get("reason", ""))
        log(request, f"agent {choice}", f"election {agent.candidate.position.election_id}")
        messages.success(request, "Result sheet signed.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("agents:desk")


@committee_required
def manage_list(request):
    """Pick an election."""
    return render(request, "agents/list.html",
                  {"elections": Election.objects.order_by("-start_time")})


@committee_required
def manage(request, pk):
    """Accredit one agent per candidate, answer reports, read signatures."""
    election = get_object_or_404(Election, pk=pk)
    positions = list(election.positions.prefetch_related("candidates__agent"))
    names = dict(VoterList.objects.values_list("reg_no", "full_name"))
    for position in positions:
        position.people = list(position.candidates.all())
        for candidate in position.people:
            candidate.watcher = getattr(candidate, "agent", None)
            candidate.watcher_name = candidate.watcher and names.get(candidate.watcher.reg_no, "")
    return render(request, "agents/manage.html", {
        "election": election, "positions": positions,
        "editable": election.status in ("draft", "open"),
        "reports": Report.objects.filter(election=election)
        .select_related("candidate", "user").order_by("-created_at"),
        "signoffs": SignOff.objects.filter(election=election)
        .select_related("candidate", "user").order_by("created_at")})


@committee_required
@require_POST
def assign(request, pk):
    """Accredit or replace a candidate's agent."""
    candidate = get_object_or_404(Candidate, pk=pk)
    election_id = candidate.position.election_id
    try:
        services.assign(candidate, request.POST.get("reg_no", ""))
        log(request, "agent assigned", f"candidate {pk}: {candidate.agent.reg_no}"
            if hasattr(candidate, "agent") else f"candidate {pk}")
        messages.success(request, f"Agent assigned for {candidate.full_name}.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("agents:manage", election_id)


@committee_required
@require_POST
def remove(request, pk):
    """Withdraw accreditation."""
    agent = get_object_or_404(Agent, pk=pk)
    election_id = agent.candidate.position.election_id
    try:
        detail = f"candidate {agent.candidate_id}: {agent.reg_no}"
        services.remove(agent)
        log(request, "agent removed", detail)
        messages.success(request, "Agent removed.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect("agents:manage", election_id)


@committee_required
@require_POST
def reply(request, pk):
    """Answer a report. The report itself is never edited."""
    item = get_object_or_404(Report, pk=pk)
    text = request.POST.get("reply", "").strip()
    if text and Report.objects.filter(pk=pk, reply="").update(reply=text[:500]):
        log(request, "report answered", f"report {pk}")
        messages.success(request, "Reply sent.")
    return redirect("agents:manage", item.election_id)
