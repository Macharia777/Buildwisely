from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [('budget', '0001_initial')]

    operations = [
        migrations.AddField(
            model_name='boqitem',
            name='section',
            field=models.CharField(max_length=200, blank=True, default=''),
        ),
        migrations.AddField(
            model_name='boqitem',
            name='sub_section',
            field=models.CharField(max_length=200, blank=True, default=''),
        ),
        migrations.AddField(
            model_name='boqitem',
            name='order',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AlterModelOptions(
            name='boqitem',
            options={'ordering': ['section', 'sub_section', 'order', 'item_description']},
        ),
    ]
