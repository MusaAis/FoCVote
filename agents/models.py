"""Candidates' agents (the observers), their reports and their count sign-off."""
from django.conf import settings
from django.db import models


class Agent(models.Model):
    """The one student the committee accredits to watch for a candidate.

    Stored by registration number, so an agent can be assigned before signing up.
    The agent keeps their own password and can still vote.
    """

    candidate = models.OneToOneField("elections.Candidate", on_delete=models.CASCADE,
                                     related_name="agent")
    reg_no = models.CharField(max_length=30, db_index=True)
    assigned_at = models.DateTimeField(auto_now_add=True)


class Report(models.Model):
    """A complaint or observation from an agent, with the committee's answer."""

    election = models.ForeignKey("elections.Election", on_delete=models.PROTECT)
    candidate = models.ForeignKey("elections.Candidate", on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    text = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    reply = models.CharField(max_length=500, blank=True)


class SignOff(models.Model):
    """The agent's signature on the result sheet: accept or dispute, once."""

    election = models.ForeignKey("elections.Election", on_delete=models.PROTECT)
    candidate = models.ForeignKey("elections.Candidate", on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    accepted = models.BooleanField()
    reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["election", "candidate"], name="one_signoff_per_candidate")]
