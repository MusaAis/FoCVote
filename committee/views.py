"""Committee dashboard and system administrator pages."""
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User, VoterList
from agents.models import Report
from elections.models import Election
from results.models import AuditLog
from results.services import log, turnout

from . import forms, services
from .models import CommitteeMember
from .permissions import committee_required, sysadmin_required


@committee_required
def dashboard(request):
    """The committee's overview."""
    rows = [turnout(e) for e in Election.objects.order_by("-start_time")]
    return render(request, "committee/dashboard.html", {
        "rows": rows, "voters": VoterList.objects.count(),
        "open_reports": Report.objects.filter(reply="").count()})


def names():
    """Registration number to full name."""
    return dict(VoterList.objects.values_list("reg_no", "full_name"))


def named(seats):
    """Add each person's name from the voter list."""
    known = names()
    for seat in seats:
        seat.name = known.get(seat.user.reg_no, seat.user.reg_no)
    return seats


@sysadmin_required
def system(request):
    """Read-only health and summary page."""
    elections = dict(Election.objects.values_list("status").annotate(n=Count("pk")))
    return render(request, "system/dashboard.html", {
        "voters": VoterList.objects.count(),
        "members": services.active_members().count(),
        "has_chair": services.active_members().filter(is_chair=True).exists(),
        "elections": [(label, elections.get(value, 0)) for value, label in Election.Status.choices],
        "entries": AuditLog.objects.select_related("user").order_by("-created_at", "-pk")[:10],
        "version": settings.APP_VERSION, "debug": settings.DEBUG})


@sysadmin_required
def members(request):
    """The current committee."""
    seats = named(list(services.active_members().order_by("-is_chair", "appointed_at")))
    return render(request, "system/members.html", {"seats": seats})


@sysadmin_required
def history(request):
    """People who were removed."""
    seats = named(list(CommitteeMember.objects.filter(removed_at__isnull=False)
                       .select_related("user", "appointed_by").order_by("-removed_at")))
    return render(request, "system/history.html", {"seats": seats})


@sysadmin_required
def appoint(request):
    """Search registered students."""
    form = forms.MemberSearchForm(request.GET or None)
    found = []
    if form.is_valid() and form.cleaned_data["q"]:
        q = form.cleaned_data["q"].strip()
        numbers = VoterList.objects.filter(
            Q(reg_no__icontains=q) | Q(full_name__icontains=q)).values("reg_no")
        seated = services.active_members().values("user_id")
        known = names()
        found = list(User.objects.filter(reg_no__in=numbers, role="voter", is_active=True)
                     .exclude(pk__in=seated).order_by("reg_no")[:25])
        for user in found:
            user.name = known.get(user.reg_no, "")
    return render(request, "system/appoint.html", {"form": form, "found": found})


def confirmed(request, action, done, question, button):
    """Show a confirm page; on POST run one appointment rule and report the result."""
    if request.method == "POST":
        try:
            seat = action()
            done(seat)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        return redirect("committee:members")
    return render(request, "accounts/form.html",
                  {"title": question, "button": button, "form": None})


@sysadmin_required
def appoint_confirm(request, pk):
    """Appoint one student."""
    user = get_object_or_404(User, pk=pk, role="voter")

    def done(seat):
        """Record and announce."""
        log(request, "committee_appointed", user.reg_no)
        messages.success(request, f"{user.reg_no} is now a committee member.")
    return confirmed(request, lambda: services.appoint(request.user, user), done,
                     f"Appoint {user.reg_no} to the committee?", "Appoint member")


@sysadmin_required
def remove(request, pk):
    """Remove one member."""
    seat = get_object_or_404(services.active_members(), pk=pk)

    def done(removed):
        """Record and announce."""
        log(request, "committee_removed", removed.user.reg_no)
        messages.success(request, f"{removed.user.reg_no} removed from the committee.")
    return confirmed(request, lambda: services.remove(request.user, pk), done,
                     f"Remove {seat.user.reg_no} from the committee?", "Remove member")


@sysadmin_required
def chair(request, pk):
    """Name the chair."""
    seat = get_object_or_404(services.active_members(), pk=pk)

    def done(new):
        """Record and announce."""
        log(request, "chair_changed", new.user.reg_no)
        messages.success(request, f"{new.user.reg_no} is now the chair.")
    return confirmed(request, lambda: services.set_chair(request.user, pk), done,
                     f"Make {seat.user.reg_no} the chair?", "Set as chair")
