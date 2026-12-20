import uuid
from django.db import models
from .validators import validate_file_type, validate_file_size


class Contract(models.Model):
    CONTRACT_TYPE_CHOICES = [
        ('MAIN',         'Main Contract'),
        ('SUB_CONTRACT', 'Sub-Contract'),
        ('FIDIC_FORM',   'FIDIC Form'),
        ('BOND',         'Bond'),
        ('INSURANCE',    'Insurance'),
        ('OTHER',        'Other'),
    ]
    STATUS_CHOICES = [
        ('DRAFT',      'Draft'),
        ('EXECUTED',   'Executed'),
        ('EXPIRED',    'Expired'),
        ('TERMINATED', 'Terminated'),
    ]

    id                = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project           = models.ForeignKey(
        'projects.Project', on_delete=models.CASCADE, related_name='contracts'
    )
    reference         = models.CharField(max_length=50)
    title             = models.CharField(max_length=300)
    contract_type     = models.CharField(max_length=12, choices=CONTRACT_TYPE_CHOICES)
    party             = models.CharField(max_length=200)
    contract_value    = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    date_signed       = models.DateField(null=True, blank=True)
    commencement_date = models.DateField(null=True, blank=True)
    completion_date   = models.DateField(null=True, blank=True)
    status            = models.CharField(max_length=12, choices=STATUS_CHOICES, default='DRAFT')
    # File is nullable — contract can be registered before the signed PDF is uploaded.
    # Status transitions are free (no enforcement) — contract status drives no financial figure
    # and genuinely cycles (e.g. EXECUTED → DRAFT on correction).
    file              = models.FileField(
        upload_to='contracts/', null=True, blank=True,
        validators=[validate_file_type, validate_file_size],
    )
    notes             = models.TextField(blank=True, default='')
    recorded_by       = models.CharField(max_length=200, blank=True, default='')
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['reference']

    def __str__(self):
        return f'{self.reference} – {self.title}'
