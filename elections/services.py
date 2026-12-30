"""Business rules for elections: draft lock and poll control."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Election


def require_draft(election):
    """Structure is locked once polls open."""
    if election.status != Election.Status.DRAFT:
        raise PermissionDenied


@transaction.atomic
def open_polls(pk):
    """Draft to open, only when there is a real choice to make."""
    election = Election.objects.select_for_update().get(pk=pk)
    require_draft(election)
    positions = election.positions.all()
    if not positions:
        raise ValidationError("Add at least one position first.")
    if any(p.candidates.count() < 2 for p in positions):
        raise ValidationError("Every position needs at least two candidates.")
    if election.end_time <= timezone.now():
        raise ValidationError("The end time has passed. Edit it first.")
    election.status = Election.Status.OPEN
    election.save()


def close_polls(pk):
    """Open to closed."""
    changed = Election.objects.filter(pk=pk, status=Election.Status.OPEN).update(
        status=Election.Status.CLOSED)
    if not changed:
        raise ValidationError("Only an open election can be closed.")


@transaction.atomic
def create_election(form, rows):
    """Save the election, then each filled-in candidate row under its position."""
    election = form.save()
    for row in rows:
        if not row.has_changed():
            continue
        title = row.cleaned_data["position"]
        position = (election.positions.filter(title__iexact=title).first()
                    or election.positions.create(title=title))
        candidate = row.save(commit=False)
        candidate.position = position
        candidate.save()
    return election
