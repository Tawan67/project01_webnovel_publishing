"""Fill Novel.title_tokens for novels created before title search (req_015)."""

from django.db import migrations

from novels.search import tokenize


def backfill(apps, schema_editor):
    Novel = apps.get_model("novels", "Novel")
    for novel in Novel.objects.only("id", "title").iterator():
        Novel.objects.filter(pk=novel.pk).update(title_tokens=tokenize(novel.title))


class Migration(migrations.Migration):

    dependencies = [
        ("novels", "0006_novel_title_tokens"),
    ]

    operations = [
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
