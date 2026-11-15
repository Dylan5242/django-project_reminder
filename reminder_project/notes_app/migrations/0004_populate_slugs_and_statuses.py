from django.db import migrations
from django.utils.text import slugify
from unidecode import unidecode


def populate_slugs_and_statuses(apps, schema_editor):
    Note = apps.get_model("notes_app", "Note")
    for note in Note.objects.all().order_by("pk"):
        transliterated = unidecode(note.title)
        base_slug = slugify(transliterated) or "note"
        note.slug = f"{base_slug}-{note.pk}"
        note.save(update_fields=["slug"])

    Reminder = apps.get_model("notes_app", "Reminder")
    Reminder.objects.filter(is_completed=True).update(status="completed")
    Reminder.objects.filter(is_completed=False).update(status="active")


def reverse_slugs_and_statuses(apps, schema_editor):
    Reminder = apps.get_model("notes_app", "Reminder")
    Reminder.objects.filter(status="completed").update(is_completed=True)
    Reminder.objects.exclude(status="completed").update(is_completed=False)


class Migration(migrations.Migration):

    dependencies = [
        ('notes_app', '0003_note_slug_reminder_is_critical_reminder_status'),
    ]

    operations = [
        migrations.RunPython(
            populate_slugs_and_statuses,
            reverse_slugs_and_statuses,
        ),
    ]
