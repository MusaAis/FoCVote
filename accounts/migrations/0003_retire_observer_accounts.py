"""Observers are now candidates' agents: switch off the old password accounts."""
from django.db import migrations


def retire(apps, schema_editor):
    """Disable, not delete, because the audit log points at these accounts."""
    apps.get_model("accounts", "User").objects.filter(role="observer").update(is_active=False)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_alter_otpcode_purpose")]
    operations = [migrations.RunPython(retire, migrations.RunPython.noop)]
