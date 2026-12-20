import uuid
from datetime import timedelta
from django.db import models


class ProgramTask(models.Model):

    class Status(models.TextChoices):
        NOT_STARTED = 'NOT_STARTED', 'Not Started'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED   = 'COMPLETED',   'Completed'
        DELAYED     = 'DELAYED',     'Delayed'

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project          = models.ForeignKey(
        'projects.Project', on_delete=models.CASCADE, related_name='program_tasks'
    )
    # Nullable: a task may belong to a phase or sit loose at project level.
    phase            = models.ForeignKey(
        'phases.Phase', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='program_tasks'
    )
    name             = models.CharField(max_length=300)
    description      = models.TextField(blank=True, default='')
    start_date       = models.DateField()
    # user_start_date: what the user explicitly set. propagate_dates resets
    # start_date to this value before each forward pass, enabling correct undo.
    user_start_date  = models.DateField(null=True, blank=True)
    # duration_days: user-set base. Never mutated by variations — see effective_duration_days.
    duration_days    = models.PositiveIntegerField(default=1)
    progress_percent = models.PositiveIntegerField(default=0)
    status           = models.CharField(
        max_length=15, choices=Status.choices, default=Status.NOT_STARTED
    )
    order            = models.PositiveIntegerField(default=0)
    notes            = models.TextField(blank=True, default='')
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'start_date']

    def __str__(self):
        return f"{self.project.name}: {self.name}"

    @property
    def effective_duration_days(self) -> int:
        """Base duration + sum of approved variation time impacts pointing at this task.
        Uses _var_impact_cache when set by propagate_dates to avoid N+1 queries."""
        if hasattr(self, '_var_impact_cache'):
            return max(1, self.duration_days + self._var_impact_cache)
        from apps.variations.models import Variation   # lazy — breaks circular import
        from django.db.models import Sum
        impact = Variation.objects.filter(
            affected_task=self, status='APPROVED'
        ).aggregate(total=Sum('time_impact_days'))['total'] or 0
        return max(1, self.duration_days + impact)

    @property
    def end_date(self):
        return self.start_date + timedelta(days=max(self.effective_duration_days - 1, 0))


class TaskDependency(models.Model):
    predecessor = models.ForeignKey(
        ProgramTask, on_delete=models.CASCADE, related_name='dependents'
    )
    successor = models.ForeignKey(
        ProgramTask, on_delete=models.CASCADE, related_name='dependencies'
    )
    lag_days = models.IntegerField(default=0)

    class Meta:
        unique_together = ('predecessor', 'successor')

    def __str__(self):
        return f"{self.predecessor.name} → {self.successor.name}"
