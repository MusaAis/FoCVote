"""Turnout, tally and the audit log."""
from ipaddress import ip_address

from django.db.models import Count

from accounts.models import VoterList
from accounts.views import client_ip
from voting.models import BallotChoice, VoteStatus

from .models import AuditLog


def log(request, action, details="", user=None):
    """Add one audit entry. Never pass a voter's choices."""
    who = user or getattr(request, "user", None)
    try:
        ip = str(ip_address(client_ip(request)))
    except ValueError:
        ip = None
    AuditLog.objects.create(user=who if who and who.is_authenticated else None,
                            action=action, details=details[:500], ip_address=ip)


def turnout(election):
    """How many of the eligible students have voted."""
    eligible = VoterList.objects.count()
    voted = VoteStatus.objects.filter(election=election).count()
    return {"election": election, "eligible": eligible, "voted": voted,
            "percent": round(100 * voted / eligible, 1) if eligible else 0}


def tally(election):
    """Rows of (position, name, votes). Refused while polls are not closed."""
    if election.status not in ("closed", "published"):
        raise ValueError("Counts are hidden until the polls close.")
    found = BallotChoice.objects.filter(ballot__election=election)
    counts = {(r["position"], r["candidate"]): r["n"]
              for r in found.values("position", "candidate").annotate(n=Count("pk"))}
    rows = []
    for p in election.positions.all():
        people = [(c.full_name, counts.get((p.pk, c.pk), 0)) for c in p.candidates.all()]
        people.sort(key=lambda row: -row[1])
        people.append(("Abstain", counts.get((p.pk, None), 0)))
        rows += [(p.title, name, n) for name, n in people]
    return rows
