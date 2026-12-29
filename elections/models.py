"""Elections, positions and candidates."""
from django.db import models


class Election(models.Model):
    """One association election."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.DRAFT, db_index=True)

    def __str__(self):
        """Readable name."""
        return self.title


class Position(models.Model):
    """A post being contested. Each voter picks at most one candidate."""

    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name="positions")
    title = models.CharField(max_length=100)
    max_choices = models.PositiveSmallIntegerField(default=1, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["election", "title"], name="unique_position_per_election")]


class Candidate(models.Model):
    """A person standing for a position."""

    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name="candidates")
    full_name = models.CharField(max_length=150)
    reg_no = models.CharField(max_length=30, blank=True)
    manifesto = models.TextField(blank=True)
    photo = models.ImageField(upload_to="candidates/", blank=True)
