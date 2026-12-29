"""Who voted (VoteStatus) is kept fully apart from what was chosen (Ballot)."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class VoteStatus(models.Model):
    """Records THAT a user voted, never what they chose."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    election = models.ForeignKey("elections.Election", on_delete=models.PROTECT)
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["user", "election"], name="one_vote_per_user_per_election")]


class Ballot(models.Model):
    """An anonymous ballot. NEVER add a user field or an exact time."""

    # Random ids: counting numbers would reveal the order people voted in.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.ForeignKey("elections.Election", on_delete=models.PROTECT)
    ballot_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    cast_at = models.DateField(default=timezone.localdate, editable=False)


class BallotChoice(models.Model):
    """The choice for one position. An empty candidate means abstain."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ballot = models.ForeignKey(Ballot, on_delete=models.PROTECT, related_name="choices")
    position = models.ForeignKey("elections.Position", on_delete=models.PROTECT)
    candidate = models.ForeignKey("elections.Candidate", on_delete=models.PROTECT,
                                  null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["ballot", "position"], name="one_choice_per_position")]
