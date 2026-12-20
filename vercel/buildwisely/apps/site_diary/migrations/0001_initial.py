import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('media_gallery', '0004_add_phase_fk'),
        ('projects', '0004_project_overheads_allowance'),
    ]

    operations = [
        migrations.CreateModel(
            name='DailySiteReport',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('date', models.DateField()),
                ('weather', models.CharField(
                    choices=[
                        ('SUNNY',  'Sunny'),
                        ('CLOUDY', 'Cloudy'),
                        ('RAIN',   'Rain'),
                        ('STORM',  'Storm'),
                        ('OTHER',  'Other'),
                    ],
                    default='SUNNY', max_length=10,
                )),
                ('weather_notes',     models.TextField(blank=True, default='')),
                ('workable',          models.BooleanField(default=True)),
                ('manpower_count',    models.PositiveIntegerField(default=0)),
                ('work_done',         models.TextField()),
                ('equipment_on_site', models.TextField(blank=True, default='')),
                ('deliveries',        models.TextField(blank=True, default='')),
                ('issues',            models.TextField(blank=True, default='')),
                ('visitors',          models.TextField(blank=True, default='')),
                ('recorded_by',       models.CharField(blank=True, default='', max_length=255)),
                ('created_at',        models.DateTimeField(auto_now_add=True)),
                ('updated_at',        models.DateTimeField(auto_now=True)),
                ('photos', models.ManyToManyField(
                    blank=True,
                    related_name='site_reports',
                    to='media_gallery.mediafile',
                )),
                ('project', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='site_reports',
                    to='projects.project',
                )),
            ],
            options={
                'ordering': ['-date'],
                'unique_together': {('project', 'date')},
            },
        ),
    ]
