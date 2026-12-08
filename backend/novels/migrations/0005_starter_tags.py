"""Starter tag list (req_020): romance, comedy, glue, drama. Admins manage the list afterwards."""

from django.db import migrations

STARTER_TAGS = ["romance", "comedy", "glue", "drama"]


def add_tags(apps, schema_editor):
    Tag = apps.get_model("novels", "Tag")
    for name in STARTER_TAGS:
        Tag.objects.get_or_create(name=name, defaults={"slug": name})


class Migration(migrations.Migration):
    dependencies = [("novels", "0004_deleted_at")]

    operations = [migrations.RunPython(add_tags, migrations.RunPython.noop)]
