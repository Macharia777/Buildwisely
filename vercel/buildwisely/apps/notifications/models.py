
"""Notification models."""
import uuid
from django.db import models
from django.conf import settings


class Notification(models.Model):
    """User notifications."""

    class Type(models.TextChoices):
        PHASE_UPDATE = 'PHASE_UPDATE', 'Phase Update'
        MESSAGE = 'MESSAGE', 'Message'
        BUDGET_ALERT = 'BUDGET_ALERT', 'Budget Alert'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=50, choices=Type.choices)
    title = models.CharField(max_length=255)
    message = models.TextField()
    link = models.URLField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['is_read']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return self.title
