"""Rules for agents."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from accounts.models import VoterList, normalise_reg_no
from committee.services import is_member_reg_no
from elections.models import Election

from .models import Agent, Report, SignOff

MAX_REPORTS = 20  # per candidate per election, so the list cannot be flooded


def agents_of(user):
    """This person's assignments. Only an active voter account can be an agent."""
    if not (user.is_authenticated and user.is_active and user.role == "voter"):
        return Agent.objects.none()
    return Agent.objects.filter(reg_no=user.reg_no).select_related(
        "candidate__position__election")


def lock_election(pk):
    """Hold the election row so it cannot change while we check it."""
    return Election.objects.select_for_update().get(pk=pk)


def require_not_counted(election):
    """Agents are accredited before the count, never after."""
    if election.status not in ("draft", "open"):
        raise ValidationError("Agents cannot be changed after the polls close.")


@transaction.atomic
def assign(candidate, reg_no):
    """Accredit a listed student as this candidate's only agent."""
    election = lock_election(candidate.position.election_id)
    require_not_counted(election)
    reg_no = normalise_reg_no(reg_no)
    if not VoterList.objects.filter(reg_no=reg_no).exists():
        raise ValidationError(f"{reg_no or 'That number'} is not on the voter list.")
    if is_member_reg_no(reg_no):
        raise ValidationError("A committee member cannot be an agent.")
    if candidate.position.election.positions.filter(candidates__reg_no__iexact=reg_no).exists():
        raise ValidationError("A candidate in this election cannot be an agent.")
    if Agent.objects.filter(reg_no=reg_no, candidate__position__election=election
                            ).exclude(candidate=candidate).exists():
        raise ValidationError("This student is already an agent for another candidate.")
    Agent.objects.update_or_create(candidate=candidate, defaults={"reg_no": reg_no})


@transaction.atomic
def remove(agent):
    """Withdraw an agent's accreditation."""
    require_not_counted(lock_election(agent.candidate.position.election_id))
    agent.delete()


def file_report(agent, user, text):
    """Record a complaint while polls are open or the count is awaiting publication."""
    election = agent.candidate.position.election
    text = text.strip()
    if election.status not in ("open", "closed"):
        raise ValidationError("Reports are taken from the opening of polls until publication.")
    if not text:
        raise ValidationError("Write what you saw first.")
    if Report.objects.filter(election=election, candidate=agent.candidate).count() >= MAX_REPORTS:
        raise ValidationError("Report limit reached. Speak to the committee directly.")
    Report.objects.create(election=election, candidate=agent.candidate, user=user, text=text[:500])


def sign_off(agent, user, accepted, reason):
    """Sign the result sheet once, after the polls close and before publication."""
    election = agent.candidate.position.election
    reason = reason.strip()
    if election.status != "closed":
        raise ValidationError("You can sign only after polls close and before publication.")
    if not accepted and not reason:
        raise ValidationError("Give your reason for disputing the count.")
    try:
        with transaction.atomic():
            SignOff.objects.create(election=election, candidate=agent.candidate, user=user,
                                   accepted=accepted, reason=reason[:500])
    except IntegrityError:
        raise ValidationError("This result sheet is already signed.")
