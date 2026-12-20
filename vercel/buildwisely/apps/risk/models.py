import uuid
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


def _severity_band(score: int) -> str:
    if score <= 4:
        return 'LOW'
    if score <= 9:
        return 'MEDIUM'
    if score <= 16:
        return 'HIGH'
    return 'CRITICAL'


class Risk(models.Model):
    CATEGORY_CHOICES = [
        ('SAFETY',        'Safety'),
        ('FINANCIAL',     'Financial'),
        ('SCHEDULE',      'Schedule'),
        ('QUALITY',       'Quality'),
        ('ENVIRONMENTAL', 'Environmental'),
        ('OTHER',         'Other'),
    ]
    STATUS_CHOICES = [
        ('OPEN',       'Open'),
        ('MITIGATING', 'Mitigating'),
        ('CLOSED',     'Closed'),
    ]

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project          = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='risks')
    title            = models.CharField(max_length=200)
    description      = models.TextField(blank=True, default='')
    category         = models.CharField(max_length=15, choices=CATEGORY_CHOICES)
    likelihood       = models.SmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    impact           = models.SmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    mitigation       = models.TextField(blank=True, default='')
    owner            = models.CharField(max_length=200, blank=True, default='')
    status           = models.CharField(max_length=12, choices=STATUS_CHOICES, default='OPEN')
    date_identified  = models.DateField()
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-likelihood', '-impact']

    @property
    def severity(self) -> str:
        return _severity_band(self.likelihood * self.impact)
