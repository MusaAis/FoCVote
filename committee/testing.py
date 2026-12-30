"""Accounts that the tests need."""
from django.utils import timezone

from accounts.models import User, VoterList

from . import services
from .models import CommitteeMember

PASSWORD = "test-Pass-482"


def sysadmin(name="root"):
    """A system administrator."""
    return User.objects.filter(reg_no=name).first() or User.objects.create_user(
        name, f"{name}@example.com", PASSWORD, role=User.Role.SYSADMIN, is_active=True)


def voter(reg_no, listed=True):
    """A registered, active student."""
    if listed:
        VoterList.objects.get_or_create(reg_no=reg_no, defaults={"full_name": f"Student {reg_no}"})
    return User.objects.filter(reg_no=reg_no).first() or User.objects.create_user(
        reg_no, f"{reg_no.lower().replace('/', '')}@example.com", PASSWORD, is_active=True)


def member(reg_no="M1", chair=False, listed=True):
    """A committee member, or the chair. listed=False is like a migrated old admin."""
    user = voter(reg_no, listed)
    if listed:
        seat = services.appoint(sysadmin(), user)
    else:
        seat = CommitteeMember.objects.create(user=user, appointed_at=timezone.now())
    if chair:
        services.set_chair(sysadmin(), seat.pk)
    return user
