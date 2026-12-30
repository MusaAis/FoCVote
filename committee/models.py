"""Who sits on the Electoral Committee."""
from django.conf import settings
from django.db import models
from django.db.models import Q


class CommitteeMember(models.Model):
    """A voter appointed to the committee. Removal is soft: rows are never deleted."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name="committee_seat")
    is_chair = models.BooleanField(default=False)
    appointed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     null=True, blank=True, related_name="appointments_made")
    appointed_at = models.DateTimeField()
    removed_at = models.DateTimeField(null=True, blank=True)
    # 1 for the active chair, empty for everyone else. A unique column allows only
    # one such row on MySQL too, which has no conditional unique constraints.
    chair_slot = models.PositiveSmallIntegerField(null=True, unique=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(
            name="chair_slot_matches_chair",
            condition=Q(chair_slot__isnull=False, chair_slot=1, is_chair=True,
                        removed_at__isnull=True)
            | (Q(chair_slot__isnull=True) & (Q(is_chair=False) | Q(removed_at__isnull=False))))]

    def save(self, *args, **kwargs):
        """Keep chair_slot in step with is_chair and removed_at."""
        self.chair_slot = 1 if self.is_chair and self.removed_at is None else None
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Removal sets removed_at instead."""
        raise PermissionError("Committee records are never deleted.")
