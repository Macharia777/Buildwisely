import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models


class PaymentCertificate(models.Model):
    STATUS_DRAFT = 'DRAFT'
    STATUS_SUBMITTED = 'SUBMITTED'
    STATUS_CERTIFIED = 'CERTIFIED'
    STATUS_APPROVED = 'APPROVED'
    STATUS_PAID = 'PAID'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_SUBMITTED, 'Submitted'),
        (STATUS_CERTIFIED, 'Certified by architect'),
        (STATUS_APPROVED, 'Approved by client'),
        (STATUS_PAID, 'Paid'),
    ]

    STATUS_ORDER = [STATUS_DRAFT, STATUS_SUBMITTED, STATUS_CERTIFIED, STATUS_APPROVED, STATUS_PAID]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.CASCADE,
        related_name='payment_certificates',
    )
    certificate_number = models.PositiveIntegerField()
    # Empty on certificates made before milestones existed.
    milestone = models.OneToOneField(
        'phases.PaymentMilestone', on_delete=models.SET_NULL, null=True, blank=True, related_name='certificate',
    )
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    retention_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('10.00'))
    notes = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)

    # Timestamps
    submitted_at = models.DateTimeField(null=True, blank=True)
    certified_at = models.DateTimeField(null=True, blank=True)
    certified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    return_reason = models.TextField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Snapshot fields — frozen on submission, so the architect, client and manager all
    # sign the same figures. Cleared only if the certificate is returned.
    certified_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    certified_gross = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    certified_retention_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    certified_cumulative_net = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    sub_contractor = models.ForeignKey(
        'contractors.SubContractor', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='certificates',
    )

    class Meta:
        ordering = ['certificate_number']
        unique_together = [('project', 'certificate_number')]

    def __str__(self):
        return f"Cert #{self.certificate_number} — {self.project}"

    @property
    def is_editable(self):
        return self.status == self.STATUS_DRAFT

    def live_gross(self):
        """Value of the work done so far, at BOQ rates."""
        from apps.budget.boq import boq_progress
        return boq_progress(self.project)['done'].quantize(Decimal('0.01'))

    @property
    def is_frozen(self):
        return self.certified_gross is not None

    def freeze(self, percent):
        gross = self.live_gross()
        self.certified_percent = percent
        self.certified_gross = gross
        self.certified_retention_amount = gross * (self.retention_percent / Decimal('100'))
        self.certified_cumulative_net = gross - self.certified_retention_amount

    def unfreeze(self):
        self.certified_percent = self.certified_gross = None
        self.certified_retention_amount = self.certified_cumulative_net = None

    def live_cumulative_net(self):
        gross = self.live_gross()
        retention = gross * (self.retention_percent / Decimal('100'))
        return gross - retention

    def previous_cumulative_net(self):
        """certified_cumulative_net of the most recent certified cert before this one."""
        prev = (
            PaymentCertificate.objects
            .filter(
                project=self.project,
                status__in=[self.STATUS_CERTIFIED, self.STATUS_APPROVED, self.STATUS_PAID],
                certificate_number__lt=self.certificate_number,
            )
            .order_by('-certificate_number')
            .first()
        )
        return prev.certified_cumulative_net if prev else Decimal('0.00')


    def net_due(self):
        net = self.certified_cumulative_net if self.is_frozen else self.live_cumulative_net()
        return (net - self.previous_cumulative_net()).quantize(Decimal('0.01'))

    def paid_total(self):
        """Money both sides agree was paid."""
        payments = list(self.payments.all())
        if self.status == self.STATUS_PAID and not payments:
            return self.net_due()  # Recorded before payments were confirmed one by one.
        return sum((p.amount for p in payments if p.status in CertificatePayment.COUNTED), Decimal('0'))

    def left_to_pay(self):
        """What the client has not entered yet, leaving out payments that never arrived."""
        if self.status != self.STATUS_APPROVED:
            return Decimal('0')
        entered = sum((p.amount for p in self.payments.all() if p.status != CertificatePayment.NOT_RECEIVED), Decimal('0'))
        return max(self.net_due() - entered, Decimal('0'))

    def settle(self, now):
        """An approved certificate is paid once the agreed payments reach the amount due."""
        if self.status == self.STATUS_APPROVED and self.paid_total() >= self.net_due():
            self.status = self.STATUS_PAID
            self.paid_at = now


class PaymentSheetEntry(models.Model):
    MPESA  = 'MPESA'
    BANK   = 'BANK'
    CASH   = 'CASH'
    CHEQUE = 'CHEQUE'
    MODE_CHOICES = [
        (MPESA,  'M-Pesa'),
        (BANK,   'Bank'),
        (CASH,   'Cash'),
        (CHEQUE, 'Cheque'),
    ]

    PENDING = 'PENDING'
    PAID    = 'PAID'
    STATUS_CHOICES = [(PENDING, 'Pending'), (PAID, 'Paid')]

    id                  = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project             = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='payment_entries')
    payee_name          = models.CharField(max_length=200)
    amount              = models.DecimalField(max_digits=14, decimal_places=2)
    payment_mode        = models.CharField(max_length=10, choices=MODE_CHOICES, default=MPESA)
    payment_date        = models.DateField()
    reference           = models.CharField(max_length=100, blank=True, default='')
    status              = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    notes               = models.TextField(blank=True, default='')
    related_certificate = models.ForeignKey(
        PaymentCertificate, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='payment_entries',
    )
    sub_contractor = models.ForeignKey(
        'contractors.SubContractor', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='payment_entries',
    )
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-payment_date', '-created_at']

    def __str__(self):
        return f"{self.payee_name} — {self.amount} ({self.payment_mode})"


class CertificatePayment(models.Model):
    """A payment the client made outside the system, and whether it arrived."""

    WAITING = 'WAITING'
    RECEIVED = 'RECEIVED'
    NOT_RECEIVED = 'NOT_RECEIVED'
    CLIENT_ONLY = 'CLIENT_ONLY'
    STATUS_CHOICES = [
        (WAITING, 'Waiting for the manager'),
        (RECEIVED, 'Received'),
        (NOT_RECEIVED, 'Not received'),
        (CLIENT_ONLY, 'Recorded by the client only'),  # Self-managed: nobody else can confirm.
    ]
    COUNTED = (RECEIVED, CLIENT_ONLY)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    certificate = models.ForeignKey(PaymentCertificate, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    method = models.CharField(max_length=10, choices=PaymentSheetEntry.MODE_CHOICES)
    paid_on = models.DateField()
    reference = models.CharField(max_length=100, blank=True)
    paid_to = models.CharField(max_length=200, blank=True)
    receipt = models.FileField(
        upload_to='receipts/', blank=True, null=True,
        validators=[FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png', 'webp'])])
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=WAITING)
    reason = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.amount} for {self.certificate}'


class CostReview(models.Model):
    """One check of a project's figures. Findings are advice for the client."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='cost_reviews')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    figures_hash = models.CharField(max_length=64)
    summary = models.TextField(blank=True)
    findings = models.JSONField(default=list)
    model = models.CharField(max_length=60, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    # The AI did not answer, so the review has findings but no note.
    failed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
