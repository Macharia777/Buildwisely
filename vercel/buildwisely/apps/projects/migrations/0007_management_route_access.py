import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def keep_managers_in_control(apps, schema_editor):
    """The route used to be only a label. Now it decides who may work on a project,

    so existing projects stay with their manager until the client chooses again.
    """
    projects = apps.get_model('projects', 'Project').objects
    projects.filter(budget_approval_status='APPROVED').update(management_route='CONTRACTOR')
    projects.exclude(budget_approval_status='APPROVED').update(management_route=None)


class Migration(migrations.Migration):
    dependencies = [('projects', '0006_optional_project_client')]

    operations = [
        migrations.AddField(
            model_name='project',
            name='client_areas',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AlterField(
            model_name='project',
            name='manager',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='managed_projects', to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(keep_managers_in_control, migrations.RunPython.noop),
    ]
