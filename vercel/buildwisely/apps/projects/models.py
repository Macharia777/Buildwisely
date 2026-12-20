"""Project models."""
import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.conf import settings


class Project(models.Model):
    """Represents a construction project."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        PENDING_BUDGET_APPROVAL = 'PENDING_BUDGET_APPROVAL', 'Pending Budget Approval'
        CHANGES_REQUESTED = 'CHANGES_REQUESTED', 'Changes Requested'
        BUDGET_APPROVED = 'BUDGET_APPROVED', 'Budget Approved'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class BudgetApprovalStatus(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        CHANGES_REQUESTED = 'CHANGES_REQUESTED', 'Changes Requested'
        APPROVED = 'APPROVED', 'Approved'

    class ManagementRoute(models.TextChoices):
        SELF       = 'SELF',       'Self-managed'
        CONTRACTOR = 'CONTRACTOR', 'Contractor'
        HYBRID     = 'HYBRID',     'Hybrid'

    # Work that can be split between client and manager in a hybrid project.
    AREAS = {
        'costs': 'Budget and costs',
        'boq': 'BOQ and certificates',
        'materials': 'Materials',
        'labour': 'Labour',
        'contracts': 'Contractors and contracts',
        'site': 'Site, quality and safety',
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='client_projects',
        null=True, blank=True,  # A manager can start a draft before linking a client.
    )
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='managed_projects',
        null=True, blank=True,  # None when self-managed, or until a manager is added.
    )
    status = models.CharField(max_length=40, choices=Status.choices, default=Status.DRAFT)
    budget_approval_status = models.CharField(max_length=30, choices=BudgetApprovalStatus.choices, default=BudgetApprovalStatus.DRAFT)
    budget_submitted_at = models.DateTimeField(blank=True, null=True)
    budget_approved_at = models.DateTimeField(blank=True, null=True)
    budget_rejected_at = models.DateTimeField(blank=True, null=True)
    budget_rejection_comment = models.TextField(blank=True)
    budget_revision_notes = models.TextField(blank=True)
    approved_initial_budget_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    overheads_allowance = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=255)
    # Where the building site is. Site photos are checked against it.
    site_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                        validators=[MinValueValidator(-90), MaxValueValidator(90)])
    site_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                         validators=[MinValueValidator(-180), MaxValueValidator(180)])
    site_radius_m = models.PositiveIntegerField(default=200, validators=[MinValueValidator(50), MaxValueValidator(2000)])
    # How the client pays the contractor. Written by the manager only.
    payment_details = models.TextField(blank=True, max_length=1000)
    payment_details_changed_at = models.DateTimeField(null=True, blank=True)
    start_date = models.DateField()
    expected_end_date = models.DateField()
    actual_end_date = models.DateField(blank=True, null=True)
    total_budget = models.DecimalField(max_digits=12, decimal_places=2)
    current_phase = models.ForeignKey(
        'phases.Phase',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='current_projects',
    )
    management_route = models.CharField(
        max_length=20,
        choices=ManagementRoute.choices,
        blank=True,
        null=True,
        default=None,
    )
    # In a hybrid project, the areas the client runs. The manager runs the rest.
    client_areas = models.JSONField(default=list, blank=True)
    completion_percentage = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['client']),
            models.Index(fields=['manager']),
            models.Index(fields=['status']),
            models.Index(fields=['budget_approval_status']),
        ]

    def __str__(self):
        return self.name

    def calculate_completion(self):
        phases = self.phases.all()
        if not phases.exists():
            return 0
        return int(sum(p.progress_percentage for p in phases) / phases.count())

    def update_current_phase(self):
        active_phase = self.phases.filter(status='IN_PROGRESS').order_by('order').first()
        self.current_phase = active_phase
        self.save(update_fields=['current_phase'])

    @property
    def approved_budget_total(self):
        """Everything the client approved, including items added after the first budget."""
        total = self.budget_items.filter(is_locked=True).aggregate(total=models.Sum('budgeted_amount'))['total']
        return total or self.approved_initial_budget_total

    def approve_budget(self, client):
        """Lock every item as the approved budget."""
        from django.utils import timezone
        now = timezone.now()
        total = self.budget_items.aggregate(total=models.Sum('budgeted_amount'))['total'] or 0
        self.budget_items.update(
            is_locked=True, status='APPROVED_LOCKED', locked_at=now,
            client_approved_by=client, client_approved_at=now,
        )
        self.budget_approval_status = self.BudgetApprovalStatus.APPROVED
        self.status = self.Status.BUDGET_APPROVED
        self.budget_approved_at = now
        self.approved_initial_budget_total = self.total_budget = total
        self.budget_rejection_comment = ''
        self.save()

    def get_statistics(self):
        return {
            'completion_percentage': self.calculate_completion(),
            'phase_count': self.phases.count(),
        }


class ProjectMember(models.Model):
    class Role(models.TextChoices):
        OWNER = 'OWNER', 'Owner'
        MEMBER = 'MEMBER', 'Member'
        VIEWER = 'VIEWER', 'Viewer'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('project', 'user')

    def __str__(self):
        return f"{self.user} -> {self.project}"
