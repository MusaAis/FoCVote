"""python manage.py seed_demo: load FAKE data for development."""
import os
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User, VoterList
from elections.models import Election

POSITIONS = {
    "President": ["Demo Amina", "Demo Bello", "Demo Chidi"],
    "General Secretary": ["Demo Daniel", "Demo Esther"],
    "Treasurer": ["Demo Farida", "Demo Garba"],
}


class Command(BaseCommand):
    """Safe to run twice: existing records are left alone."""

    help = "Create demo users, 30 fake voters and one sample election."

    @transaction.atomic
    def handle(self, *args, **options):
        """Create the demo records."""
        password = os.getenv("DEMO_PASSWORD")
        if not password:
            raise CommandError("Set DEMO_PASSWORD in your .env file first.")
        for reg_no, role in (("ADMIN001", User.Role.ADMIN), ("OBSERVER001", User.Role.OBSERVER)):
            if not User.objects.filter(reg_no=reg_no).exists():
                User.objects.create_user(reg_no, f"{reg_no.lower()}@example.com",
                                         password, role=role, is_active=True)
        for number in range(1, 31):
            VoterList.objects.get_or_create(
                reg_no=f"DEMO/CSC/{number:03}",
                defaults={"full_name": f"Demo Student {number}", "level": "300"})
        now = timezone.now()
        election, _ = Election.objects.get_or_create(
            title="Sample Association Election",
            defaults={"start_time": now, "end_time": now + timedelta(days=7)})
        for title, names in POSITIONS.items():
            position, _ = election.positions.get_or_create(title=title)
            for name in names:
                position.candidates.get_or_create(full_name=name)
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
