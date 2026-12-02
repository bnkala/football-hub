import re
from datetime import date

from django.db import migrations


def normalize_manager_birth_dates(apps, schema_editor):
    Manager = apps.get_model("managers", "Manager")
    db_alias = schema_editor.connection.alias

    managers = Manager.objects.using(db_alias).all()

    for manager in managers.iterator():
        raw_value = manager.date_of_birth

        if raw_value is None:
            continue

        value = raw_value.strip()

        if not value:
            manager.date_of_birth = None
            manager.save(
                using=db_alias,
                update_fields=["date_of_birth"],
            )
            continue

        if re.fullmatch(r"[0-9]{4}/[0-9]{2}/[0-9]{2}", value):
            value = value.replace("/", "-")

        try:
            if not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
                value,
            ):
                raise ValueError("Unsupported date format")

            normalized = date.fromisoformat(value).isoformat()

        except ValueError as exc:
            raise ValueError(
                f"Manager ID {manager.pk} has an invalid "
                "date of birth. Correct the record before "
                "continuing the migration."
            ) from exc

        if raw_value != normalized:
            manager.date_of_birth = normalized
            manager.save(
                using=db_alias,
                update_fields=["date_of_birth"],
            )


class Migration(migrations.Migration):

    dependencies = [
        ("managers", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            normalize_manager_birth_dates,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
