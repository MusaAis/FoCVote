"""Users, the eligible voter list and one-time codes."""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models


def normalise_reg_no(value):
    """Trim and uppercase, so ' fcp/1 ' and 'FCP/1' are the same student."""
    return value.strip().upper()


class VoterList(models.Model):
    """A student who is allowed to vote."""

    reg_no = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    level = models.CharField(max_length=10)

    def save(self, *args, **kwargs):
        """Store reg_no in one standard form."""
        self.reg_no = normalise_reg_no(self.reg_no)
        super().save(*args, **kwargs)

    def __str__(self):
        """Readable name."""
        return self.reg_no


class UserManager(BaseUserManager):
    """Creates users identified by registration number."""

    def create_user(self, reg_no, email, password=None, **extra):
        """Create a user with a hashed password."""
        user = self.model(reg_no=reg_no, email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, *args, **kwargs):
        """Django's createsuperuser would skip the password rules."""
        raise NotImplementedError("Use: python manage.py createsysadmin")

    def get_by_natural_key(self, reg_no):
        """Let login accept lowercase or padded reg_no."""
        return self.get(reg_no__iexact=reg_no.strip())


class User(AbstractBaseUser):
    """A person who can log in. Inactive until the email is verified."""

    class Role(models.TextChoices):
        VOTER = "voter", "Voter"
        SYSADMIN = "sysadmin", "System administrator"

    reg_no = models.CharField(max_length=30, unique=True)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.VOTER)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "reg_no"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["email"]
    objects = UserManager()

    def save(self, *args, **kwargs):
        """Registration numbers are upper case; system administrator names lower case."""
        self.reg_no = (self.reg_no.strip().lower() if self.role == self.Role.SYSADMIN
                       else normalise_reg_no(self.reg_no))
        super().save(*args, **kwargs)


class OTPCode(models.Model):
    """A one-time code. Only its hash is stored."""

    class Purpose(models.TextChoices):
        SIGNUP = "signup", "Sign-up"
        RESET = "reset", "Password reset"
        EMAIL = "email", "Email change"

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=10, choices=Purpose.choices)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)
