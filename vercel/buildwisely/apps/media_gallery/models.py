
"""Media gallery models."""
import uuid
from math import asin, cos, radians, sin, sqrt
from django.db import models
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone


class MediaFolder(models.Model):
    """Folder for organizing media by phase."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='media_folders')
    phase = models.ForeignKey('phases.Phase', on_delete=models.CASCADE, related_name='media_folders')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_locked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def lock_folder(self):
        self.is_locked = True
        self.save(update_fields=['is_locked'])

    def unlock_folder(self):
        self.is_locked = False
        self.save(update_fields=['is_locked'])

    def get_image_count(self):
        return self.media_files.count()


# A phone reading less exact than this says little about where the photo was taken.
MAX_ACCURACY_M = 100


def metres_between(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = (radians(float(v)) for v in (lat1, lon1, lat2, lon2))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * asin(sqrt(min(h, 1)))


class MediaFile(models.Model):
    """Media file stored for a project."""

    class FileType(models.TextChoices):
        IMAGE = 'IMAGE', 'Image'
        VIDEO = 'VIDEO', 'Video'

    class AccessLevel(models.TextChoices):
        OWNER_ONLY = 'OWNER_ONLY', 'Owner Only'
        PROJECT_TEAM = 'PROJECT_TEAM', 'Project Team'
        PUBLIC = 'PUBLIC', 'Public'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='media_files')
    phase = models.ForeignKey('phases.Phase', on_delete=models.SET_NULL, blank=True, null=True, related_name='media_files')
    phase_folder = models.ForeignKey(MediaFolder, on_delete=models.SET_NULL, blank=True, null=True, related_name='media_files')
    file_type = models.CharField(max_length=10, choices=FileType.choices)
    file = models.FileField(upload_to='uploads/')
    original_file = models.FileField(upload_to='uploads/originals/', blank=True, null=True)
    thumbnail = models.ImageField(upload_to='uploads/thumbnails/', blank=True, null=True)
    caption = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    file_size = models.PositiveIntegerField(default=0)
    width = models.PositiveIntegerField(blank=True, null=True)
    height = models.PositiveIntegerField(blank=True, null=True)
    duration = models.PositiveIntegerField(blank=True, null=True)
    is_watermarked = models.BooleanField(default=True)
    watermark_text = models.CharField(max_length=255, blank=True)
    download_count = models.PositiveIntegerField(default=0)
    view_count = models.PositiveIntegerField(default=0)
    is_public = models.BooleanField(default=False)
    access_level = models.CharField(max_length=20, choices=AccessLevel.choices, default=AccessLevel.PROJECT_TEAM)
    metadata_stripped = models.BooleanField(default=False)
    # Set once, on upload. captured_live: taken with the camera inside the app.
    captured_live = models.BooleanField(default=False)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                   validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True,
                                    validators=[MinValueValidator(-180), MaxValueValidator(180)])
    accuracy_m = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    # The work this photo shows, and the certificate it supports.
    boq_item = models.ForeignKey('budget.BOQItem', on_delete=models.SET_NULL, null=True, blank=True, related_name='photos')
    certificate = models.ForeignKey(
        'finance.PaymentCertificate', on_delete=models.SET_NULL, null=True, blank=True, related_name='photos')
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    accepted_reason = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['file_type']),
        ]

    def __str__(self):
        return self.caption or str(self.id)

    @property
    def is_locked(self):
        """Photos behind a submitted certificate are evidence and stay as they are."""
        return bool(self.certificate_id) and self.certificate.status != 'DRAFT'

    def distance_m(self):
        """Distance from the site, or None when there is no live, exact enough location."""
        site = self.project
        if not self.captured_live or None in (
                self.latitude, self.longitude, self.accuracy_m, site.site_latitude, site.site_longitude):
            return None
        if self.accuracy_m > MAX_ACCURACY_M:
            return None
        return round(metres_between(self.latitude, self.longitude, site.site_latitude, site.site_longitude))

    def proof_status(self):
        distance = self.distance_m()
        if distance is not None and distance <= self.project.site_radius_m:
            return 'VERIFIED'
        if self.accepted_reason:
            return 'ACCEPTED'
        return 'NO_LOCATION' if distance is None else 'OFF_SITE'

    def get_file_url(self):
        return self.file.url if self.file else ''

    def log_access(self, user, action):
        MediaAccessLog.objects.create(
            media_file=self,
            user=user,
            action=action,
            ip_address='0.0.0.0',
            user_agent='unknown',
        )


class FolderPermission(models.Model):
    """User permissions for a folder."""

    class PermissionLevel(models.TextChoices):
        VIEW = 'VIEW', 'View'
        DOWNLOAD = 'DOWNLOAD', 'Download'
        UPLOAD = 'UPLOAD', 'Upload'
        MANAGE = 'MANAGE', 'Manage'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    folder = models.ForeignKey(MediaFolder, on_delete=models.CASCADE, related_name='permissions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    permission_level = models.CharField(max_length=20, choices=PermissionLevel.choices)
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='folder_permissions_granted')
    expires_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('folder', 'user')

    def __str__(self):
        return f"{self.user} - {self.folder}"


class MediaAccessLog(models.Model):
    """Track media access."""

    class Action(models.TextChoices):
        VIEW = 'VIEW', 'View'
        DOWNLOAD = 'DOWNLOAD', 'Download'
        SHARE = 'SHARE', 'Share'
        DELETE = 'DELETE', 'Delete'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    media_file = models.ForeignKey(MediaFile, on_delete=models.CASCADE, related_name='access_logs')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    action = models.CharField(max_length=20, choices=Action.choices)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=['media_file']),
            models.Index(fields=['user']),
            models.Index(fields=['action']),
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        return f"{self.media_file} - {self.action}"


class ShareLink(models.Model):
    """Share links for media files."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    media_files = models.ManyToManyField(MediaFile, related_name='share_links')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    share_token = models.CharField(max_length=255, unique=True, db_index=True)
    password = models.CharField(max_length=255, blank=True)
    max_views = models.PositiveIntegerField(blank=True, null=True)
    current_views = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.share_token

    def is_valid(self):
        return self.is_active and timezone.now() < self.expires_at

    def increment_view_count(self):
        self.current_views += 1
        self.save(update_fields=['current_views'])

    def revoke(self):
        self.is_active = False
        self.save(update_fields=['is_active'])


class SuspiciousActivity(models.Model):
    """Suspicious activity tracker."""

    class Severity(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='suspicious_activities')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    activity_type = models.CharField(max_length=100)
    description = models.TextField()
    ip_address = models.GenericIPAddressField()
    severity = models.CharField(max_length=20, choices=Severity.choices)
    is_resolved = models.BooleanField(default=False)
    detected_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['user']),
            models.Index(fields=['severity']),
            models.Index(fields=['detected_at']),
        ]

    def __str__(self):
        return f"{self.project} - {self.activity_type}"
