"""python manage.py createsysadmin: the one account that appoints the committee."""
from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from accounts.models import User, VoterList

MIN_LENGTH = 12


class Command(BaseCommand):
    """Runs on the server only, so no web page can create this account."""

    help = "Create a system administrator."

    def handle(self, *args, **options):
        """Ask, check and create."""
        username = input("Username: ").strip().lower()
        if not username or len(username) > 30:
            raise CommandError("Give a username of 1 to 30 characters.")
        if VoterList.objects.filter(reg_no__iexact=username).exists():
            raise CommandError("That is a registration number on the voter list.")
        if User.objects.filter(reg_no__iexact=username).exists():
            raise CommandError("That username is taken.")
        email = input("Email: ").strip()
        try:
            validate_email(email)
        except ValidationError:
            raise CommandError("That is not a valid email address.")
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("That email is already used. Use a separate one.")
        password = getpass("Password (12 characters or more): ")
        if password != getpass("Password again: "):
            raise CommandError("The passwords do not match.")
        if len(password) < MIN_LENGTH:
            raise CommandError(f"The password needs at least {MIN_LENGTH} characters.")
        try:
            validate_password(password, User(reg_no=username, email=email))
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))
        User.objects.create_user(username, email, password,
                                 role=User.Role.SYSADMIN, is_active=True)
        self.stdout.write(self.style.SUCCESS(f"System administrator '{username}' created."))
