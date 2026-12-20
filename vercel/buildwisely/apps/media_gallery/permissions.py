
"""Media gallery permissions."""
from rest_framework import permissions
from .models import FolderPermission, MediaAccessLog
from django.utils import timezone
from datetime import timedelta


class CanAccessMediaFolder(permissions.BasePermission):
    """Check if user can access a folder."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_staff:
            return True
        if obj.project.client == user or obj.project.manager == user:
            return True
        permission = FolderPermission.objects.filter(folder=obj, user=user).first()
        if not permission:
            return False
        if permission.expires_at and permission.expires_at < timezone.now():
            return False
        return True


class CanDownloadMedia(permissions.BasePermission):
    """Check if user can download media."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        today_downloads = MediaAccessLog.objects.filter(
            user=user,
            action='DOWNLOAD',
            timestamp__gte=timezone.now() - timedelta(days=1),
        ).count()
        if today_downloads >= 50:
            return False
        return True
