"""Quality Assurance models."""
import uuid
from django.db import models


class QAChecklist(models.Model):
    OPEN   = 'OPEN'
    PASSED = 'PASSED'
    FAILED = 'FAILED'
    STATUS_CHOICES = [(OPEN, 'Open'), (PASSED, 'Passed'), (FAILED, 'Failed')]

    id             = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project        = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='qa_checklists')
    title          = models.CharField(max_length=200)
    phase          = models.ForeignKey(
        'phases.Phase', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='qa_checklists',
    )
    boq_item       = models.ForeignKey(
        'budget.BOQItem', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='qa_checklists',
    )
    inspector_name = models.CharField(max_length=200, blank=True, default='')
    status         = models.CharField(max_length=10, choices=STATUS_CHOICES, default=OPEN)
    notes          = models.TextField(blank=True, default='')
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class QAItem(models.Model):
    PASS_R = 'PASS'
    FAIL_R = 'FAIL'
    NA     = 'NA'
    RESULT_CHOICES = [(PASS_R, 'Pass'), (FAIL_R, 'Fail'), (NA, 'N/A')]

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    checklist   = models.ForeignKey(QAChecklist, on_delete=models.CASCADE, related_name='items')
    description = models.TextField()
    result      = models.CharField(max_length=4, choices=RESULT_CHOICES, default=NA)
    comment     = models.TextField(blank=True, default='')
    order       = models.PositiveIntegerField(default=0)
    media_files = models.ManyToManyField(
        'media_gallery.MediaFile', blank=True, related_name='qa_items',
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return self.description[:80]
