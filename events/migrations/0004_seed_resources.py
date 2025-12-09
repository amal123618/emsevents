from django.db import migrations


def create_resources(apps, schema_editor):
    Resource = apps.get_model('events', 'Resource')
    names = [
        "Projector",
        "Sound System",
        "Whiteboard",
        "Microphone",
        "Laptops",
        "Internet Access",
        "Sports Equipment",
    ]
    for name in names:
        Resource.objects.get_or_create(name=name)


def delete_resources(apps, schema_editor):
    Resource = apps.get_model('events', 'Resource')
    names = [
        "Projector",
        "Sound System",
        "Whiteboard",
        "Microphone",
        "Laptops",
        "Internet Access",
        "Sports Equipment",
    ]
    Resource.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0003_seed_venues'),
    ]

    operations = [
        migrations.RunPython(create_resources, delete_resources),
    ]
