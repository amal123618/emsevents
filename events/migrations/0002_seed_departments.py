from django.db import migrations


def create_departments(apps, schema_editor):
    Department = apps.get_model('events', 'Department')
    defaults = [
        ("CSE", "Computer Science and Engineering"),
        ("ECE", "Electronics and Communication Engineering"),
        ("ME", "Mechanical Engineering"),
        ("CE", "Civil Engineering"),
    ]
    for code, name in defaults:
        Department.objects.get_or_create(code=code, defaults={"name": name})


def delete_departments(apps, schema_editor):
    Department = apps.get_model('events', 'Department')
    codes = ["CSE", "ECE", "ME", "CE"]
    Department.objects.filter(code__in=codes).delete()


class Migration(migrations.Migration):

    dependencies = [
        # Run after the UserProfile migration to avoid multiple leaf nodes
        ('events', '0002_userprofile'),
    ]

    operations = [
        migrations.RunPython(create_departments, delete_departments),
    ]
