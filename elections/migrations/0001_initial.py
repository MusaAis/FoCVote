"""First migration for elections."""
import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Creates the elections tables."""

    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name="Election", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=150)),
            ("description", models.TextField(blank=True)),
            ("start_time", models.DateTimeField()),
            ("end_time", models.DateTimeField()),
            ("status", models.CharField(choices=[("draft", "Draft"), ("open", "Open"), ("closed", "Closed"), ("published", "Published")], db_index=True, default="draft", max_length=10)),
        ]),
        migrations.CreateModel(name="Position", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=100)),
            ("election", models.ForeignKey(related_name="positions", on_delete=django.db.models.deletion.CASCADE, to="elections.election")),
        ]),
        migrations.AddConstraint("position", models.UniqueConstraint(fields=["election", "title"], name="unique_position_per_election")),
        migrations.CreateModel(name="Candidate", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("full_name", models.CharField(max_length=150)),
            ("reg_no", models.CharField(blank=True, max_length=30)),
            ("manifesto", models.TextField(blank=True)),
            ("photo", models.ImageField(blank=True, upload_to="candidates/")),
            ("position", models.ForeignKey(related_name="candidates", on_delete=django.db.models.deletion.CASCADE, to="elections.position")),
        ]),
    ]
