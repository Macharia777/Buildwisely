from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('projects', '0005_add_management_route')]

    operations = [
        migrations.AlterField(
            model_name='project',
            name='client',
            field=models.ForeignKey(
                settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                related_name='client_projects', null=True, blank=True,
            ),
        ),
    ]
