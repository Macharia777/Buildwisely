from django.db import migrations


def add_milestones(apps, schema_editor):
    """Give every existing project the five standard certificate milestones."""
    Project = apps.get_model('projects', 'Project')
    PaymentMilestone = apps.get_model('phases', 'PaymentMilestone')
    PaymentMilestone.objects.bulk_create(
        PaymentMilestone(project=project, number=number, target_percent=number * 20, name=f'Certificate {number}')
        for project in Project.objects.all() for number in range(1, 6)
    )


def remove_milestones(apps, schema_editor):
    apps.get_model('phases', 'PaymentMilestone').objects.filter(number__isnull=False).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('phases', '0004_certificate_milestones'),
        ('projects', '0006_optional_project_client'),
    ]

    operations = [migrations.RunPython(add_milestones, remove_milestones)]
