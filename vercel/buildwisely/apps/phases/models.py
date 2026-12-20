"""Phase models — extended with full construction workflow support."""
import uuid
from django.db import models
from django.conf import settings


class Phase(models.Model):
    """Project construction phase."""

    class Status(models.TextChoices):
        NOT_STARTED     = 'NOT_STARTED',     'Not Started'
        IN_PROGRESS     = 'IN_PROGRESS',     'In Progress'
        COMPLETED       = 'COMPLETED',       'Completed'
        ON_HOLD         = 'ON_HOLD',         'On Hold'
        DELAYED         = 'DELAYED',         'Delayed'
        NEEDS_APPROVAL  = 'NEEDS_APPROVAL',  'Needs Approval'

    class ClientApproval(models.TextChoices):
        APPROVED           = 'APPROVED',           'Approved'
        CHANGES_REQUESTED  = 'CHANGES_REQUESTED',  'Changes Requested'
        QUESTION_RAISED    = 'QUESTION_RAISED',     'Question Raised'

    id                  = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project             = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='phases')
    name                = models.CharField(max_length=255)
    order               = models.PositiveIntegerField()
    status              = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    description         = models.TextField(blank=True)

    # Dates
    start_date          = models.DateField(blank=True, null=True)
    end_date            = models.DateField(blank=True, null=True)        # expected completion
    actual_completion   = models.DateField(blank=True, null=True)        # real completion

    # Progress
    progress_percentage = models.PositiveIntegerField(default=0)

    # Manager updates
    manager_notes       = models.TextField(blank=True)                   # live site update from manager
    delay_reason        = models.TextField(blank=True)                   # if DELAYED

    # Client approval
    client_approval     = models.CharField(
        max_length=20, choices=ClientApproval.choices, blank=True, null=True
    )
    client_approval_note = models.TextField(blank=True)                  # client's comment when approving/requesting
    client_approved_at  = models.DateTimeField(blank=True, null=True)

    # Team
    assigned_workers    = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True)

    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('project', 'order')
        ordering        = ['order']

    def __str__(self):
        return f"{self.project.name}: {self.name}"

    def update_progress(self, percentage):
        self.progress_percentage = min(100, max(0, percentage))
        self.save(update_fields=['progress_percentage', 'updated_at'])

    def mark_complete(self):
        from django.utils import timezone
        self.status              = self.Status.COMPLETED
        self.progress_percentage = 100
        self.actual_completion   = timezone.now().date()
        self.save(update_fields=['status', 'progress_percentage', 'actual_completion', 'updated_at'])

    def get_duration(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days
        return None


class PhaseComment(models.Model):
    """Comments on a phase."""

    phase      = models.ForeignKey(Phase, on_delete=models.CASCADE, related_name='comments')
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment    = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} on {self.phase}"


class PhaseProgress(models.Model):
    """Daily progress snapshot per phase."""

    phase      = models.ForeignKey(Phase, on_delete=models.CASCADE, related_name='progress_updates')
    date       = models.DateField()
    percentage = models.PositiveIntegerField()
    notes      = models.TextField(blank=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.phase} — {self.date}: {self.percentage}%"


class PhaseIssue(models.Model):
    """Issues and risks tracked per phase."""

    class IssueType(models.TextChoices):
        MATERIAL_DELAY  = 'MATERIAL_DELAY',  'Material Delay'
        WEATHER_DELAY   = 'WEATHER_DELAY',   'Weather Delay'
        BUDGET_INCREASE = 'BUDGET_INCREASE', 'Budget Increase'
        LABOUR_SHORTAGE = 'LABOUR_SHORTAGE', 'Labour Shortage'
        DESIGN_CHANGE   = 'DESIGN_CHANGE',   'Design Change Needed'
        QUALITY_ISSUE   = 'QUALITY_ISSUE',   'Quality Issue'
        OTHER           = 'OTHER',           'Other'

    class IssueStatus(models.TextChoices):
        OPEN       = 'OPEN',       'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'Being Addressed'
        RESOLVED   = 'RESOLVED',   'Resolved'

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phase        = models.ForeignKey(Phase, on_delete=models.CASCADE, related_name='issues')
    issue_type   = models.CharField(max_length=20, choices=IssueType.choices, default=IssueType.OTHER)
    title        = models.CharField(max_length=255)
    description  = models.TextField()
    impact       = models.TextField(blank=True)
    action_taken = models.TextField(blank=True)
    status       = models.CharField(max_length=15, choices=IssueStatus.choices, default=IssueStatus.OPEN)
    reported_by  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.phase} — {self.title}"


class PaymentMilestone(models.Model):
    """Payment milestone linked to a project phase."""

    class PaymentStatus(models.TextChoices):
        NOT_DUE = 'NOT_DUE', 'Not Due'
        PENDING = 'PENDING', 'Pending'
        PAID    = 'PAID',    'Paid'
        OVERDUE = 'OVERDUE', 'Overdue'

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project     = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='payment_milestones')
    phase       = models.ForeignKey(Phase, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_milestone')
    # Certificate milestones are numbered, and fall due when the BOQ reaches target_percent.
    number         = models.PositiveSmallIntegerField(blank=True, null=True)
    target_percent = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    name        = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    amount      = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date    = models.DateField(blank=True, null=True)
    paid_date   = models.DateField(blank=True, null=True)
    status      = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.NOT_DUE)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['number', 'due_date']
        unique_together = [('project', 'number')]

    def __str__(self):
        return f"{self.project.name} — {self.name}: {self.amount}"


DEFAULT_MILESTONE_TARGETS = (20, 40, 60, 80, 100)


def create_default_milestones(project):
    """Five certificates at even steps of BOQ value."""
    PaymentMilestone.objects.bulk_create(
        PaymentMilestone(project=project, number=number, target_percent=target, name=f'Certificate {number}')
        for number, target in enumerate(DEFAULT_MILESTONE_TARGETS, start=1)
    )
