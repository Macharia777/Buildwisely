"""Budget models."""
import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class BudgetItem(models.Model):
    """Budget items for projects."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        PENDING_APPROVAL = 'PENDING_APPROVAL', 'Pending Approval'
        APPROVED_LOCKED = 'APPROVED_LOCKED', 'Approved and Locked'
        REJECTED = 'REJECTED', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='budget_items')
    category = models.CharField(max_length=100)
    item_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    budgeted_amount = models.DecimalField(max_digits=12, decimal_places=2)
    actual_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.DRAFT)
    proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='budget_items_proposed', blank=True, null=True)
    manager_approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name='budget_items_manager_approved', blank=True, null=True)
    manager_approved_at = models.DateTimeField(blank=True, null=True)
    client_approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name='budget_items_client_approved', blank=True, null=True)
    client_approved_at = models.DateTimeField(blank=True, null=True)
    client_comment = models.TextField(blank=True)
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['category']),
            models.Index(fields=['status']),
            models.Index(fields=['is_locked']),
        ]

    def __str__(self):
        return self.item_name

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                original = BudgetItem.objects.get(pk=self.pk)
                protected_fields = ['budgeted_amount', 'category', 'item_name', 'description']
                if original.is_locked and any(getattr(original, f) != getattr(self, f) for f in protected_fields):
                    raise ValidationError('Locked budget items cannot be changed.')
            except BudgetItem.DoesNotExist:
                pass
        super().save(*args, **kwargs)

    def accepted_spend(self):
        accepted = self.expense_set.filter(approval_status=Expense.ApprovalStatus.ACCEPTED)
        return accepted.aggregate(total=models.Sum('amount'))['total'] or 0

    def update_actual(self):
        self.actual_amount = self.accepted_spend()
        self.save(update_fields=['actual_amount', 'updated_at'])

    @property
    def variance(self):
        return self.budgeted_amount - self.actual_amount

    @property
    def variance_percentage(self):
        if self.budgeted_amount:
            return (self.variance / self.budgeted_amount) * 100
        return 0


class Expense(models.Model):
    """Project expenses."""

    class PaymentStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        OVERDUE = 'OVERDUE', 'Overdue'

    class ApprovalStatus(models.TextChoices):
        ACCEPTED = 'ACCEPTED', 'Accepted'
        PENDING = 'PENDING', 'Waiting for client'
        REJECTED = 'REJECTED', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='expenses')
    budget_item = models.ForeignKey(BudgetItem, on_delete=models.SET_NULL, blank=True, null=True)
    description = models.TextField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    expense_date = models.DateField()
    category = models.CharField(max_length=100)
    receipt = models.FileField(upload_to='receipts/', blank=True, null=True)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    paid_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='expenses_paid')
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='expenses_approved',
    )
    # A cost within the approved budget item counts at once. Overspend waits for the client.
    approval_status = models.CharField(max_length=10, choices=ApprovalStatus.choices, default=ApprovalStatus.ACCEPTED)
    client_comment = models.TextField(blank=True)
    decided_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['payment_status']),
            models.Index(fields=['expense_date']),
        ]

    def __str__(self):
        return self.description


class BOQItem(models.Model):
    """Bill of quantities items."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='boq_items')
    section = models.CharField(max_length=200, blank=True, default='')
    sub_section = models.CharField(max_length=200, blank=True, default='')
    item_description = models.TextField()
    unit = models.CharField(max_length=20)
    estimated_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    actual_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_rate = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=100, blank=True, default='')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['section', 'sub_section', 'order', 'item_description']

    def __str__(self):
        return self.item_description

    @property
    def total_estimated_cost(self):
        return self.estimated_quantity * self.unit_rate

    @property
    def total_actual_cost(self):
        return self.actual_quantity * self.unit_rate
