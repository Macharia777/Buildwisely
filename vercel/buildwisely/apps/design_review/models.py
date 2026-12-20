import uuid
from django.db import models


class DesignReview(models.Model):
    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project       = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='design_reviews')
    review_date   = models.DateField()
    reviewer_name = models.CharField(max_length=200)
    findings      = models.TextField()
    actions       = models.TextField(blank=True, default='')
    signed_off    = models.BooleanField(default=False)
    signed_off_by = models.CharField(max_length=200, blank=True, default='')
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-review_date']
