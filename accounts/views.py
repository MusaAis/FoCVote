"""Views for accounts. Rules live in services.py."""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import forms, services
from .decorators import admin_required
from .models import User, VoterList


def form_page(request, form, title, button, **extra):
    """Show any simple form with the shared template."""
    return render(request, "accounts/form.html",
                  {"form": form, "title": title, "button": button, **extra})


def client_ip(request):
    """Visitor address for rate limits; behind Vercel, REMOTE_ADDR is only the proxy."""
    forwarded = request.META.get("HTTP_X_VERCEL_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")


def start_code_step(request, reg_no, purpose):
    """Remember who is verifying, send a code and move on."""
    request.session["flow"] = {"reg_no": reg_no, "purpose": purpose, "verified": False}
    user = services.find_for_code(reg_no, purpose)
    if user:
        services.send_code(user, purpose)
    return redirect("accounts:verify")


def signup(request):
    """Ask for reg_no and email."""
    form = forms.SignupForm(request.POST or None)
    if form.is_valid():
        data = form.cleaned_data
        if not services.allow(f"signup:{client_ip(request)}", 100):
            form.add_error(None, "Too many tries. Wait 10 minutes.")
        elif services.register(data["reg_no"], data["email"]):
            return start_code_step(request, data["reg_no"], "signup")
        else:
            form.add_error(None, "We could not sign you up with those details. "
                                 "Check them, or contact the electoral committee.")
    return form_page(request, form, "Sign up", "Send my code")


def forgot(request):
    """Start a password reset without saying whether the account exists."""
    form = forms.RegNoForm(request.POST or None)
    if form.is_valid():
        if services.allow(f"forgot:{client_ip(request)}", 100):
            return start_code_step(request, form.cleaned_data["reg_no"], "reset")
        form.add_error(None, "Too many tries. Wait 10 minutes.")
    return form_page(request, form, "Forgot password", "Send my code")


def verify(request):
    """Check the emailed code."""
    flow = request.session.get("flow")
    if not flow:
        return redirect("accounts:login")
    form = forms.CodeForm(request.POST or None)
    if form.is_valid():
        user = services.find_for_code(flow["reg_no"], flow["purpose"])
        if user and services.check_code(user, flow["purpose"], form.cleaned_data["code"]):
            request.session["flow"] = {**flow, "verified": True}
            return redirect("accounts:set_password")
        form.add_error("code", "That code is wrong or has expired. You can ask for a new one.")
    return form_page(request, form, "Enter your code", "Check code", resend=True,
                     note="If your details are correct, we have emailed you a code.")


@require_POST
def resend(request):
    """Send another code if 60 seconds have passed."""
    flow = request.session.get("flow")
    if not flow:
        return redirect("accounts:login")
    messages.info(request, "A new code is sent if 60 seconds have passed since the last one.")
    return start_code_step(request, flow["reg_no"], flow["purpose"])


def set_password(request):
    """After a correct code, choose a password and activate the account."""
    flow = request.session.get("flow") or {}
    user = flow.get("verified") and services.find_for_code(flow["reg_no"], flow["purpose"])
    if not user:
        return redirect("accounts:login")
    form = SetPasswordForm(user, request.POST or None)
    if form.is_valid():
        if flow["purpose"] == "signup":
            user.is_active = True
        form.save()
        services.clear_failures(user.reg_no)
        del request.session["flow"]
        messages.success(request, "Password saved. You can log in now.")
        return redirect("accounts:login")
    return form_page(request, form, "Set your password", "Save password")


def log_in(request):
    """Log in, with a 10 minute lock after 5 failures."""
    form = forms.LoginForm(request.POST or None)
    if form.is_valid():
        reg_no = form.cleaned_data["reg_no"]
        if services.is_locked(reg_no, client_ip(request)):
            form.add_error(None, "Too many failed tries. Wait 10 minutes.")
        else:
            user = authenticate(request, username=reg_no,
                                password=form.cleaned_data["password"])
            if user:
                services.clear_failures(reg_no)
                login(request, user)
                return redirect("accounts:voters" if user.role == "admin"
                                else "voting:dashboard" if user.role == "voter"
                                else "results:turnout")
            services.record_failure(reg_no, client_ip(request))
            form.add_error(None, "Wrong registration number or password.")
    return form_page(request, form, "Log in", "Log in", forgot=True)


@require_POST
def log_out(request):
    """End the session."""
    logout(request)
    return redirect("home")


@login_required
def profile(request):
    """Show details and change the password."""
    form = PasswordChangeForm(request.user, request.POST or None)
    if form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, "Password changed.")
        return redirect("accounts:profile")
    voter = VoterList.objects.filter(reg_no=request.user.reg_no).first()
    return render(request, "accounts/profile.html", {"form": form, "voter": voter})


@admin_required
def voters(request):
    """Search the voter list."""
    q = request.GET.get("q", "").strip()
    found = VoterList.objects.filter(
        Q(reg_no__icontains=q) | Q(full_name__icontains=q)).order_by("reg_no")
    page = Paginator(found, 50).get_page(request.GET.get("page"))
    return render(request, "accounts/voters.html", {"page": page, "q": q})


@admin_required
def upload(request):
    """Preview a CSV, then import the good rows on confirmation."""
    if request.method == "POST" and "confirm" in request.POST:
        count = services.import_rows(request.session.pop("rows", []))
        messages.success(request, f"{count} students imported.")
        return redirect("accounts:voters")
    form = forms.UploadForm(request.POST or None, request.FILES or None)
    rows, errors = [], []
    if form.is_valid():
        rows, errors = services.read_csv(form.cleaned_data["file"])
        request.session["rows"] = rows
    return render(request, "accounts/upload.html",
                  {"form": form, "rows": rows, "errors": errors})


@admin_required
def voter_edit(request, pk=None):
    """Add or edit one student."""
    voter = get_object_or_404(VoterList, pk=pk) if pk else None
    form = forms.VoterForm(request.POST or None, instance=voter)
    if form.is_valid():
        form.save()
        messages.success(request, "Voter saved.")
        return redirect("accounts:voters")
    return form_page(request, form, "Edit voter" if pk else "Add voter", "Save voter")


@admin_required
def voter_delete(request, pk):
    """Confirm, then remove a student from the list."""
    voter = get_object_or_404(VoterList, pk=pk)
    if request.method == "POST":
        voter.delete()
        messages.success(request, "Voter deleted.")
        return redirect("accounts:voters")
    return form_page(request, None, f"Delete {voter.reg_no}?", "Delete voter",
                     note=f"{voter.full_name} will no longer be eligible to vote.")


@admin_required
def users(request):
    """Search accounts."""
    q = request.GET.get("q", "").strip()
    found = User.objects.filter(
        Q(reg_no__icontains=q) | Q(email__icontains=q)).order_by("reg_no")
    page = Paginator(found, 50).get_page(request.GET.get("page"))
    return render(request, "accounts/users.html", {"page": page, "q": q})


@admin_required
@require_POST
def toggle_user(request, pk):
    """Disable or enable an account. Admins and pending accounts are left alone."""
    user = get_object_or_404(User, pk=pk)
    if user.role != "admin" and user.has_usable_password():
        user.is_active = not user.is_active
        user.save()
        messages.success(request, f"{user.reg_no} {'enabled' if user.is_active else 'disabled'}.")
    return redirect("accounts:users")


@admin_required
def add_observer(request):
    """Create an observer account."""
    form = forms.ObserverForm(request.POST or None)
    if form.is_valid():
        data = form.cleaned_data
        User.objects.create_user(data["reg_no"], data["email"], data["password"],
                                 role="observer", is_active=True)
        messages.success(request, "Observer created.")
        return redirect("accounts:users")
    return form_page(request, form, "Add observer", "Create observer")


@login_required
def change_email(request):
    """Send a code to the new address."""
    form = forms.EmailForm(request.user, request.POST or None)
    if form.is_valid():
        email = form.cleaned_data["email"]
        if services.send_code(request.user, "email", to=email):
            request.session["new_email"] = email
            return redirect("accounts:confirm_email")
        form.add_error(None, "We could not send a code. Wait a minute and try again.")
    return form_page(request, form, "Change email", "Send code")


@login_required
def confirm_email(request):
    """Save the new address once its code is correct."""
    email = request.session.get("new_email")
    if not email:
        return redirect("accounts:change_email")
    form = forms.CodeForm(request.POST or None)
    if form.is_valid():
        taken = User.objects.filter(email__iexact=email).exists()
        if not taken and services.check_code(request.user, "email", form.cleaned_data["code"]):
            request.user.email = email
            request.user.save()
            del request.session["new_email"]
            messages.success(request, "Email changed.")
            return redirect("accounts:profile")
        form.add_error("code", "That code is wrong or has expired.")
    return form_page(request, form, "Confirm new email", "Confirm")
