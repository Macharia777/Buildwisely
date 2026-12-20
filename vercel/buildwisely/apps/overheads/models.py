import uuid
from django.db import models


class OverheadEntry(models.Model):
    WAGES = 'WAGES'
    MEP   = 'MEP'
    FUEL  = 'FUEL'
    RENT  = 'RENT'
    OTHER = 'OTHER'

    CATEGORY_CHOICES = [
        (WAGES, 'Wages / Labour'),
        (MEP,   'MEP (Water / Electricity)'),
        (FUEL,  'Fuel'),
        (RENT,  'Rent'),
        (OTHER, 'Other'),
    ]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project      = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='overhead_entries')
    category     = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    description  = models.CharField(max_length=300)
    amount       = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField()
    recurring    = models.BooleanField(default=False)
    reference    = models.CharField(max_length=200, blank=True, default='')
    notes        = models.TextField(blank=True, default='')
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-expense_date', '-created_at']
