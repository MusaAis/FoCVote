"""Old administrators become committee members; the oldest becomes chair."""
from django.db import migrations
from django.utils import timezone


def forwards(apps, schema_editor):
    """Seat every old admin and turn the account into a voter account."""
    User = apps.get_model("accounts", "User")
    Seat = apps.get_model("committee", "CommitteeMember")
    admins = list(User.objects.filter(role="admin").order_by("created_at", "pk"))
    for number, user in enumerate(admins):
        chair = number == 0  # historical models skip save(), so set the slot here
        Seat.objects.create(user=user, is_chair=chair, chair_slot=1 if chair else None,
                            appointed_at=timezone.now())
    User.objects.filter(pk__in=[u.pk for u in admins]).update(role="voter")
    if admins:
        print(f"\n  {len(admins)} old administrator(s) moved to the committee; "
              f"chair: {admins[0].reg_no}.")
    print("  Run `python manage.py createsysadmin` to create the system administrator.")


def backwards(apps, schema_editor):
    """Give seated accounts the old admin role again."""
    Seat = apps.get_model("committee", "CommitteeMember")
    User = apps.get_model("accounts", "User")
    seated = Seat.objects.filter(removed_at__isnull=True).values("user_id")
    User.objects.filter(pk__in=seated).update(role="admin")


class Migration(migrations.Migration):
    dependencies = [("committee", "0001_initial"), ("accounts", "0004_roles")]
    operations = [migrations.RunPython(forwards, backwards)]
