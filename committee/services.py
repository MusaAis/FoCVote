"""Rules for committee appointments, the chair and conflicts of interest."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import User, VoterList, normalise_reg_no
from agents.models import Agent
from elections.models import Candidate, Election

from .models import CommitteeMember

UNFINISHED_POLL = (Election.Status.OPEN, Election.Status.CLOSED)


def active_members():
    """The committee as it stands today."""
    return CommitteeMember.objects.filter(removed_at__isnull=True).select_related(
        "user", "appointed_by")


def membership(user):
    """This person's active seat, or None. Only an active voter account counts."""
    if not (user.is_authenticated and user.is_active and user.role == User.Role.VOTER):
        return None
    return active_members().filter(user=user).first()


def is_member_reg_no(reg_no):
    """Is the holder of this registration number on the committee?"""
    reg_no = normalise_reg_no(reg_no or "")
    return bool(reg_no) and active_members().filter(user__reg_no__iexact=reg_no).exists()


def conflict_of(reg_no):
    """Why this student cannot join the committee, or an empty string."""
    reg_no = normalise_reg_no(reg_no)
    if Candidate.objects.filter(reg_no__iexact=reg_no).exclude(
            position__election__status=Election.Status.PUBLISHED).exists():
        return "This student is a candidate in an election that is not yet published."
    if Agent.objects.filter(reg_no__iexact=reg_no).exclude(
            candidate__position__election__status=Election.Status.PUBLISHED).exists():
        return "This student is a candidate’s agent in an election that is not yet published."
    return ""


def appointable(user):
    """A registered, active voter account. Never a system administrator."""
    return (user.role == User.Role.VOTER and user.is_active and user.has_usable_password()
            and VoterList.objects.filter(reg_no=user.reg_no).exists())


def require_sysadmin(actor):
    """Only the system administrator changes appointments, so nobody changes their own."""
    if not (actor.is_authenticated and actor.is_active and actor.role == User.Role.SYSADMIN):
        raise PermissionDenied


def require_no_unfinished_poll():
    """The chair stays while there is a poll to close or publish."""
    if Election.objects.select_for_update().filter(status__in=UNFINISHED_POLL).exists():
        raise ValidationError("The chair cannot be removed while an election is open or "
                              "waiting to be published. Name a new chair instead.")


def _seats():
    """Lock every seat, so two changes cannot cross."""
    return list(CommitteeMember.objects.select_for_update())


@transaction.atomic
def appoint(actor, user):
    """Make a registered voter a committee member."""
    require_sysadmin(actor)
    _seats()
    if not appointable(user):
        raise ValidationError("Only a registered, active student account can be appointed.")
    problem = conflict_of(user.reg_no)
    if problem:
        raise ValidationError(problem)
    seat = CommitteeMember.objects.filter(user=user).first() or CommitteeMember(user=user)
    if seat.pk and seat.removed_at is None:
        raise ValidationError("This student is already on the committee.")
    seat.is_chair, seat.removed_at = False, None
    seat.appointed_by, seat.appointed_at = actor, timezone.now()
    seat.save()
    return seat


@transaction.atomic
def remove(actor, pk):
    """Soft removal. The row stays for the record."""
    require_sysadmin(actor)
    _seats()
    seat = active_members().filter(pk=pk).first()
    if seat is None:
        raise ValidationError("That person is not on the committee.")
    if seat.is_chair:
        require_no_unfinished_poll()
    seat.is_chair, seat.removed_at = False, timezone.now()
    seat.save()
    return seat


@transaction.atomic
def set_chair(actor, pk):
    """Name the chair. The old chair becomes a member in the same transaction."""
    require_sysadmin(actor)
    _seats()
    seat = active_members().filter(pk=pk).first()
    if seat is None or not seat.user.is_active:
        raise ValidationError("Choose an active committee member.")
    if seat.is_chair:
        raise ValidationError("This person is already the chair.")
    for old in active_members().filter(is_chair=True):
        old.is_chair = False
        old.save()
    seat.is_chair = True
    seat.save()
    return seat
