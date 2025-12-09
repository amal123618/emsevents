from django.db import migrations


def create_venues(apps, schema_editor):
    Venue = apps.get_model('events', 'Venue')
    defaults = [
        ("AUD", "School Auditorium"),
        ("LAB1", "Computer Lab 1"),
        ("LAB2", "Computer Lab 2"),
        ("CLS101", "Classroom 101"),
        ("CLS102", "Classroom 102"),
        ("SPORTS", "Sports Ground"),
    ]
    for code, name in defaults:
        # we don't have a code field on Venue, so just use name and avoid duplicates
        Venue.objects.get_or_create(name=name)


def delete_venues(apps, schema_editor):
    Venue = apps.get_model('events', 'Venue')
    names = [
        "School Auditorium",
        "Computer Lab 1",
        "Computer Lab 2",
        "Classroom 101",
        "Classroom 102",
        "Sports Ground",
    ]
    Venue.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0002_seed_departments'),
    ]

    operations = [
        migrations.RunPython(create_venues, delete_venues),
    ]
