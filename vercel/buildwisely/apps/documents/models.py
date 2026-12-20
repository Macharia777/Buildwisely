
"""Document models."""
import uuid
from django.db import models
from django.conf import settings
from .validators import validate_file_type, validate_file_size


class DocumentCategory(models.Model):
    """Document category."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.name


class Document(models.Model):
    """Project document with versioning."""

    class DrawingType(models.TextChoices):
        ARCHITECTURAL = 'ARCHITECTURAL', 'Architectural'
        STRUCTURAL    = 'STRUCTURAL',    'Structural'
        PLUMBING      = 'PLUMBING',      'Plumbing'
        ELECTRICAL    = 'ELECTRICAL',    'Electrical'
        OTHER         = 'OTHER',         'Other'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='documents')
    category = models.ForeignKey(DocumentCategory, on_delete=models.PROTECT, related_name='documents')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='documents/', validators=[validate_file_type, validate_file_size])
    file_type = models.CharField(max_length=20)
    file_size = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    version = models.PositiveIntegerField(default=1)
    is_latest = models.BooleanField(default=True)
    parent_document = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True)
    drawing_type = models.CharField(
        max_length=20,
        choices=DrawingType.choices,
        default=DrawingType.OTHER,
        blank=True,
    )
    # Architect sets this to True to publish a document to the client portal.
    # Default False keeps all uploads private/draft until explicitly shared.
    # TODO: client dashboard reads shared_with_client=True documents (future).
    shared_with_client = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['category']),
            models.Index(fields=['uploaded_by']),
        ]

    def __str__(self):
        return self.title

    def get_file_url(self):
        return self.file.url if self.file else ''

    def create_new_version(self):
        self.is_latest = False
        self.save(update_fields=['is_latest'])

    def get_file_size_readable(self):
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"
