"""First migration for voting."""
import uuid

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Creates the voting tables."""

    initial = True
    dependencies = [("elections", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="VoteStatus", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("voted_at", models.DateTimeField(auto_now_add=True)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ("election", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="elections.election")),
        ]),
        migrations.AddConstraint("votestatus", models.UniqueConstraint(fields=["user", "election"], name="one_vote_per_user_per_election")),
        migrations.CreateModel(name="Ballot", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("ballot_token", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("cast_at", models.DateField(default=django.utils.timezone.localdate, editable=False)),
            ("election", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="elections.election")),
        ]),
        migrations.CreateModel(name="BallotChoice", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("ballot", models.ForeignKey(related_name="choices", on_delete=django.db.models.deletion.PROTECT, to="voting.ballot")),
            ("position", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="elections.position")),
            ("candidate", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="elections.candidate")),
        ]),
        migrations.AddConstraint("ballotchoice", models.UniqueConstraint(fields=["ballot", "position"], name="one_choice_per_position")),
    ]
