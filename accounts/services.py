"""Business rules for accounts: sign-up, codes, limits and CSV import."""
import csv
import io
import logging
import secrets
import time
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import OTPCode, User, VoterList, normalise_reg_no

CODE_LIFE = timedelta(minutes=10)
RESEND_WAIT = timedelta(seconds=60)
MAX_TRIES = 5
IP_FAILURES = 100  # many students share one network address


def allow(key, limit=5):
    """Rate limit: True while 'key' has been used no more than 'limit' times."""
    key = f"{key}:{int(time.time() // 600)}"  # a new window every 10 minutes
    cache.add(key, 0)
    return cache.incr(key) <= limit


def is_locked(reg_no, ip=""):
    """Has this reg_no, or this address, failed to log in too often?"""
    return (cache.get(f"fail:{reg_no}", 0) >= MAX_TRIES
            or cache.get(f"failip:{ip}", 0) >= IP_FAILURES)


def record_failure(reg_no, ip=""):
    """Count a failed login for 10 minutes."""
    cache.set(f"fail:{reg_no}", cache.get(f"fail:{reg_no}", 0) + 1, 600)
    cache.set(f"failip:{ip}", cache.get(f"failip:{ip}", 0) + 1, 600)


def clear_failures(reg_no):
    """Forget failures after a successful login."""
    cache.delete(f"fail:{reg_no}")


def register(reg_no, email):
    """Create or update a pending account. Returns None if not allowed."""
    if not VoterList.objects.filter(reg_no=reg_no).exists():
        return None
    user = User.objects.filter(reg_no__iexact=reg_no).first()
    # A pending account (no password yet) may retry, e.g. after a mistyped email.
    if user and (user.is_active or user.has_usable_password()):
        return None
    if User.objects.filter(email__iexact=email).exclude(reg_no=reg_no).exists():
        return None
    if user is None:
        return User.objects.create_user(reg_no, email)
    user.email = email
    user.save()
    OTPCode.objects.filter(user=user).update(used=True)  # old email's codes die
    return user


def find_for_code(reg_no, purpose):
    """The user who may receive or use this kind of code, or None."""
    user = User.objects.filter(reg_no__iexact=normalise_reg_no(reg_no)).first()
    if user is None:
        return None
    if purpose == OTPCode.Purpose.RESET:
        return user if user.is_active else None
    return None if user.has_usable_password() else user


def send_code(user, purpose, to=None):
    """Email a new 6-digit code, at most once every 60 seconds."""
    codes = OTPCode.objects.filter(user=user, purpose=purpose)
    newest = codes.order_by("-expires_at").first()
    now = timezone.now()
    if newest and not newest.used and newest.expires_at - CODE_LIFE + RESEND_WAIT > now:
        return False
    if not allow(f"send:{user.pk}"):
        return False
    codes.update(used=True)
    code = f"{secrets.randbelow(10**6):06}"
    OTPCode.objects.create(user=user, purpose=purpose, code_hash=make_password(code),
                           expires_at=now + CODE_LIFE)
    try:
        send_mail("Your FoCVote code", f"Your code is {code}. It lasts 10 minutes.",
                  None, [to or user.email])
    except Exception:  # a mail server problem must not crash the page
        logging.getLogger(__name__).exception("Could not send a code")
        codes.update(used=True)  # lets the person ask again at once
        return False
    return True


@transaction.atomic
def check_code(user, purpose, code):
    """True once for the right code, within time and within 5 tries."""
    otp = (OTPCode.objects.select_for_update()
           .filter(user=user, purpose=purpose, used=False)
           .order_by("-expires_at").first())
    if not otp or otp.expires_at <= timezone.now() or otp.attempts >= MAX_TRIES:
        return False
    otp.attempts += 1
    otp.used = check_password(code, otp.code_hash)
    otp.save()
    return otp.used


def sysadmin_names():
    """Usernames that must never appear on the voter list."""
    names = User.objects.filter(role=User.Role.SYSADMIN).values_list("reg_no", flat=True)
    return {normalise_reg_no(name) for name in names}


def read_csv(file):
    """Split an uploaded CSV into good rows and error messages."""
    try:
        reader = csv.DictReader(io.StringIO(file.read().decode("utf-8-sig")))
        if not {"reg_no", "full_name", "level"} <= set(reader.fieldnames or []):
            return [], ["The first line must be: reg_no,full_name,level"]
        lines = list(reader)
    except (UnicodeDecodeError, csv.Error):
        return [], ["This is not a readable CSV file. Save it as CSV UTF-8."]
    rows, errors, seen = [], [], set(VoterList.objects.values_list("reg_no", flat=True))
    reserved = sysadmin_names()
    for number, line in enumerate(lines, start=2):
        row = {k: (line[k] or "").strip() for k in ("reg_no", "full_name", "level")}
        row["reg_no"] = normalise_reg_no(row["reg_no"])
        if not all(row.values()):
            errors.append(f"Line {number}: a value is missing.")
        elif len(row["reg_no"]) > 30 or len(row["full_name"]) > 150 or len(row["level"]) > 10:
            errors.append(f"Line {number}: a value is too long.")
        elif row["reg_no"] in reserved:
            errors.append(f"Line {number}: {row['reg_no']} is a reserved username.")
        elif row["reg_no"] in seen:
            errors.append(f"Line {number}: {row['reg_no']} is a duplicate.")
        else:
            seen.add(row["reg_no"])
            rows.append(row)
    return rows, errors


@transaction.atomic
def import_rows(rows):
    """Save previewed rows, skipping any added in the meantime."""
    return sum(VoterList.objects.get_or_create(
        reg_no=r["reg_no"], defaults=r)[1] for r in rows)
