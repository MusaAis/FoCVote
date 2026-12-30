"""The one-vote rule."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import VoterList
from elections.models import Election

from .models import Ballot, BallotChoice, VoteStatus


def is_ready(election):
    """A draft worth announcing: every position has a real choice."""
    positions = election.positions.all()
    return bool(positions) and all(p.candidates.count() >= 2 for p in positions)


def check_can_vote(user, election):
    """Raise ValidationError unless this user may vote in this election now."""
    now = timezone.now()
    if not (user.is_authenticated and user.is_active and user.role == "voter"
            and VoterList.objects.filter(reg_no=user.reg_no).exists()):
        raise ValidationError("This account is not on the voter list, so it cannot vote.")
    if election.status != Election.Status.OPEN or not election.start_time <= now < election.end_time:
        raise ValidationError("This election is closed.")
    if VoteStatus.objects.filter(user=user, election=election).exists():
        raise ValidationError("You have already voted in this election.")


def cast_vote(user, election_id, choices):
    """Save an anonymous ballot and mark the voter, together or not at all."""
    try:
        with transaction.atomic():
            # The lock makes votes (and closing the polls) happen one at a time.
            election = Election.objects.select_for_update().get(pk=election_id)
            check_can_vote(user, election)
            ballot = Ballot.objects.create(election=election)
            for position in election.positions.all():
                pick = choices.get(position.pk)
                candidate = position.candidates.get(pk=pick) if pick else None
                BallotChoice.objects.create(ballot=ballot, position=position, candidate=candidate)
            VoteStatus.objects.create(user=user, election=election)
    except IntegrityError:
        raise ValidationError("You have already voted in this election.")
    return ballot.ballot_token
