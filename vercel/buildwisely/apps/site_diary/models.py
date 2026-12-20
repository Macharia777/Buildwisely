import uuid
from django.db import models


class DailySiteReport(models.Model):

    class Weather(models.TextChoices):
        SUNNY  = 'SUNNY',  'Sunny'
        CLOUDY = 'CLOUDY', 'Cloudy'
        RAIN   = 'RAIN',   'Rain'
        STORM  = 'STORM',  'Storm'
        OTHER  = 'OTHER',  'Other'

    id                = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project           = models.ForeignKey(
        'projects.Project', on_delete=models.CASCADE, related_name='site_reports'
    )
    date              = models.DateField()
    weather           = models.CharField(max_length=10, choices=Weather.choices, default=Weather.SUNNY)
    weather_notes     = models.TextField(blank=True, default='')
    workable          = models.BooleanField(default=True)
    manpower_count    = models.PositiveIntegerField(default=0)
    work_done         = models.TextField()
    equipment_on_site = models.TextField(blank=True, default='')
    deliveries        = models.TextField(blank=True, default='')
    issues            = models.TextField(blank=True, default='')
    visitors          = models.TextField(blank=True, default='')
    recorded_by       = models.CharField(max_length=255, blank=True, default='')
    photos            = models.ManyToManyField(
        'media_gallery.MediaFile', blank=True, related_name='site_reports'
    )
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('project', 'date')]
        ordering        = ['-date']

    def __str__(self):
        return f"Site Diary {self.date} — {self.project_id}"
