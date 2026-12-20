import uuid
from django.db import models


class Variation(models.Model):
    STATUS_CHOICES = [
        ('SUBMITTED', 'Submitted'),
        ('APPROVED',  'Approved'),
        ('REJECTED',  'Rejected'),
    ]

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project          = models.ForeignKey(
        'projects.Project', on_delete=models.CASCADE, related_name='variations'
    )
    number           = models.CharField(max_length=50)
    title            = models.CharField(max_length=300)
    description      = models.TextField()
    reason           = models.TextField(blank=True, default='')
    # Signed decimal — positive = addition, negative = omission/credit.
    cost_impact      = models.DecimalField(max_digits=14, decimal_places=2)
    # Days added to the programme; wired into Program of Works via affected_task.
    time_impact_days = models.IntegerField(default=0)
    # Nullable — a variation may have no schedule impact, or none nominated yet.
    affected_task    = models.ForeignKey(
        'program.ProgramTask',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='variations',
    )
    status           = models.CharField(max_length=10, choices=STATUS_CHOICES, default='SUBMITTED')
    # Manager records approver name — no login required (same pattern as overheads sign-off).
    approved_by      = models.CharField(max_length=200, blank=True, default='')
    date_submitted   = models.DateField()
    date_decided     = models.DateField(null=True, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date_submitted', 'number']

    def __str__(self):
        return f'{self.number} – {self.title}'
