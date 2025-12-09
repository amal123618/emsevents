from django.db import migrations


def create_more_resources(apps, schema_editor):
    Resource = apps.get_model('events', 'Resource')
    names = [
        "AV System",
        "Hall Booking",
        "Lighting Setup",
        "Stage Decoration",
    ]
    for name in names:
        Resource.objects.get_or_create(name=name)


def delete_more_resources(apps, schema_editor):
    Resource = apps.get_model('events', 'Resource')
    names = [
        "AV System",
        "Hall Booking",
        "Lighting Setup",
        "Stage Decoration",
    ]
    Resource.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0004_seed_resources'),
    ]

    operations = [
        migrations.RunPython(create_more_resources, delete_more_resources),
    ]
