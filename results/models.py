"""The append-only audit log."""
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """One recorded action. Never put a voter's choices in 'details'."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             null=True, blank=True)
    action = models.CharField(max_length=50, db_index=True)
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def save(self, *args, **kwargs):
        """Allow new entries only."""
        if not self._state.adding:
            raise PermissionError("Audit log entries cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Refuse deletion."""
        raise PermissionError("Audit log entries cannot be deleted.")
