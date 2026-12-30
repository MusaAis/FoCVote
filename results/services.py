"""Turnout, tally and the audit log."""
from ipaddress import ip_address

from django.db.models import Count

from accounts.models import VoterList
from accounts.views import client_ip
from voting.models import Ballot, BallotChoice, VoteStatus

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
    """Who has voted, in numbers only, and whether the ballot box agrees."""
    listed = VoterList.objects
    voters = VoteStatus.objects.filter(election=election)
    eligible, voted = listed.count(), voters.count()
    done = listed.filter(reg_no__in=voters.values("user__reg_no"))
    by_level = dict(done.values_list("level").annotate(n=Count("pk")))
    levels = [{"level": level, "eligible": n, "voted": by_level.get(level, 0)}
              for level, n in listed.values_list("level").annotate(n=Count("pk")).order_by("level")]
    return {"election": election, "eligible": eligible, "voted": voted, "levels": levels,
            "boxed": Ballot.objects.filter(election=election).count(),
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
