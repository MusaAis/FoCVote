"""python manage.py seed_demo: load FAKE data for development."""
import os
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User, VoterList
from committee.services import (active_members, appoint, appointable, conflict_of,
                                set_chair)
from elections.models import Election

POSITIONS = {
    "President": ["Demo Amina", "Demo Bello", "Demo Chidi"],
    "General Secretary": ["Demo Daniel", "Demo Esther"],
    "Treasurer": ["Demo Farida", "Demo Garba"],
}


class Command(BaseCommand):
    """Safe to run twice: existing records are left alone."""

    help = "Create demo users, 30 fake voters and one sample election."

    def seed_people(self, password):
        """One system administrator, then a chair and two members."""
        sysadmin = User.objects.filter(role=User.Role.SYSADMIN).first()
        if sysadmin is None:
            sysadmin = User.objects.create_user("sysadmin", "sysadmin@example.com", password,
                                                role=User.Role.SYSADMIN, is_active=True)
        if active_members().exists():
            return  # never change a committee that somebody appointed
        for number in (1, 2, 3):
            user = User.objects.filter(reg_no=f"DEMO/CSC/{number:03}").first()
            if user is None:
                user = User.objects.create_user(f"DEMO/CSC/{number:03}",
                                                f"demo{number}@example.com",
                                                password, is_active=True)
            if not appointable(user) or conflict_of(user.reg_no):
                continue
            seat = appoint(sysadmin, user)
            if number == 1:
                set_chair(sysadmin, seat.pk)

    @transaction.atomic
    def handle(self, *args, **options):
        """Create the demo records."""
        password = os.getenv("DEMO_PASSWORD")
        if not password:
            raise CommandError("Set DEMO_PASSWORD in your .env file first.")
        if len(password) < 12:
            raise CommandError("DEMO_PASSWORD needs at least 12 characters.")
        for number in range(1, 31):
            VoterList.objects.get_or_create(
                reg_no=f"DEMO/CSC/{number:03}",
                defaults={"full_name": f"Demo Student {number}", "level": "300"})
        self.seed_people(password)
        now = timezone.now()
        election, _ = Election.objects.get_or_create(
            title="Sample Association Election",
            defaults={"start_time": now, "end_time": now + timedelta(days=7)})
        for title, names in POSITIONS.items():
            position, _ = election.positions.get_or_create(title=title)
            for name in names:
                position.candidates.get_or_create(full_name=name)
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
