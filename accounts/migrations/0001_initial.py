"""First migration for accounts."""
import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Creates the accounts tables."""

    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name="User", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("password", models.CharField(verbose_name="password", max_length=128)),
            ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
            ("reg_no", models.CharField(max_length=30, unique=True)),
            ("email", models.EmailField(max_length=254, unique=True)),
            ("role", models.CharField(choices=[("voter", "Voter"), ("admin", "Administrator"), ("observer", "Observer")], default="voter", max_length=10)),
            ("is_active", models.BooleanField(default=False)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name="VoterList", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("reg_no", models.CharField(max_length=30, unique=True)),
            ("full_name", models.CharField(max_length=150)),
            ("level", models.CharField(max_length=10)),
        ]),
        migrations.CreateModel(name="OTPCode", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("code_hash", models.CharField(max_length=128)),
            ("purpose", models.CharField(choices=[("signup", "Sign-up"), ("reset", "Password reset")], max_length=10)),
            ("expires_at", models.DateTimeField()),
            ("attempts", models.PositiveSmallIntegerField(default=0)),
            ("used", models.BooleanField(default=False)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
        ]),
    ]
