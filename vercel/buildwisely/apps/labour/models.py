import uuid
from django.db import models


class Labourer(models.Model):
    CONSTRUCTION = 'CONSTRUCTION'
    OPERATIONAL  = 'OPERATIONAL'
    LABOUR_TYPE_CHOICES = [
        (CONSTRUCTION, 'Construction'),
        (OPERATIONAL,  'Operational'),
    ]

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project          = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='labourers')
    name             = models.CharField(max_length=200)
    national_id      = models.CharField(max_length=50, blank=True, default='')
    phone            = models.CharField(max_length=30, blank=True, default='')
    next_of_kin_name  = models.CharField(max_length=200, blank=True, default='')
    next_of_kin_phone = models.CharField(max_length=30, blank=True, default='')
    trade            = models.CharField(max_length=100, blank=True, default='')
    labour_type      = models.CharField(max_length=15, choices=LABOUR_TYPE_CHOICES)
    active           = models.BooleanField(default=True)
    notes            = models.TextField(blank=True, default='')
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']


class SignInRecord(models.Model):
    id             = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    labourer       = models.ForeignKey(Labourer, on_delete=models.CASCADE, related_name='sign_ins')
    project        = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='sign_in_records')
    date           = models.DateField()
    signed_in      = models.BooleanField(default=True)
    signature_data = models.TextField(blank=True, default='')  # base64 PNG data-URL
    recorded_by    = models.CharField(max_length=200, blank=True, default='')
    notes          = models.TextField(blank=True, default='')
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        ordering        = ['-date']
        unique_together = [('labourer', 'date')]


class WagePayment(models.Model):
    PENDING = 'PENDING'
    PAID    = 'PAID'
    STATUS_CHOICES = [(PENDING, 'Pending'), (PAID, 'Paid')]

    MPESA  = 'MPESA'
    CASH   = 'CASH'
    BANK   = 'BANK'
    CHEQUE = 'CHEQUE'
    MODE_CHOICES = [
        (MPESA,  'M-Pesa'),
        (CASH,   'Cash'),
        (BANK,   'Bank Transfer'),
        (CHEQUE, 'Cheque'),
    ]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    labourer     = models.ForeignKey(Labourer, on_delete=models.CASCADE, related_name='wage_payments')
    project      = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='wage_payments')
    amount       = models.DecimalField(max_digits=14, decimal_places=2)
    period_from  = models.DateField()
    period_to    = models.DateField()
    payment_date = models.DateField()
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    mode         = models.CharField(max_length=10, choices=MODE_CHOICES)
    notes        = models.TextField(blank=True, default='')
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-payment_date']
