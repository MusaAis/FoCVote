"""Turnout, results, publishing, export and the audit log."""
import csv

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required
from agents.models import SignOff
from agents.services import agents_of
from elections.models import Election

from . import services
from .models import AuditLog


@login_required
def turnout(request):
    """The committee's live view: numbers voted, never who is winning."""
    if request.user.role != "admin":
        raise PermissionDenied
    rows = [services.turnout(e) for e in Election.objects.order_by("-start_time")]
    return render(request, "results/turnout.html", {"rows": rows})


def visible(request, pk):
    """Published results are for all; a closed count only for the admin and agents."""
    election = get_object_or_404(Election, pk=pk)
    allowed = election.status == "published" or (
        election.status == "closed" and (
            request.user.role == "admin" or agents_of(request.user).filter(
                candidate__position__election=election).exists()))
    if not allowed:
        raise PermissionDenied
    return election


@login_required
def results(request, pk):
    """The tally as a page that also prints."""
    election = visible(request, pk)
    return render(request, "results/results.html",
                  {"election": election, "rows": services.tally(election),
                   "turnout": services.turnout(election),
                   "accepted": SignOff.objects.filter(election=election, accepted=True).count(),
                   "disputed": SignOff.objects.filter(election=election, accepted=False).count()})


def safe(text):
    """Stop spreadsheet programs from running a name as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


@login_required
def export(request, pk):
    """The tally as CSV."""
    election = visible(request, pk)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="results-{pk}.csv"'
    writer = csv.writer(response)
    writer.writerow(["Position", "Candidate", "Votes"])
    writer.writerows((safe(p), safe(c), n) for p, c, n in services.tally(election))
    return response


@admin_required
@require_POST
def publish(request, pk):
    """Closed to published."""
    if Election.objects.filter(pk=pk, status="closed").update(status="published"):
        services.log(request, "publish", f"election {pk}")
    return redirect("results:results", pk)


@admin_required
def audit(request):
    """Read-only log, newest first."""
    page = Paginator(AuditLog.objects.select_related("user").order_by("-created_at", "-pk"), 50)
    return render(request, "results/audit.html", {"page": page.get_page(request.GET.get("page")), "q": ""})
