
"""Media access security middleware."""
from datetime import timedelta
from django.utils import timezone
from rest_framework.exceptions import Throttled
from .models import MediaAccessLog, SuspiciousActivity


class MediaAccessSecurityMiddleware:
    """Detect and prevent suspicious media access."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self.is_media_request(request) and request.user.is_authenticated:
            self.check_rate_limit(request)
        response = self.get_response(request)
        return response

    def is_media_request(self, request):
        return '/media/' in request.path or '/api/media/' in request.path

    def check_rate_limit(self, request):
        user = request.user
        recent_downloads = MediaAccessLog.objects.filter(
            user=user,
            action='DOWNLOAD',
            timestamp__gte=timezone.now() - timedelta(hours=1),
        ).count()
        if recent_downloads > 50:
            raise Throttled('Download limit exceeded. Please try again later.')
        recent_access = MediaAccessLog.objects.filter(
            user=user,
            timestamp__gte=timezone.now() - timedelta(minutes=1),
        ).count()
        if recent_access > 20:
            SuspiciousActivity.objects.create(
                project=user.managed_projects.first(),
                user=user,
                activity_type='RAPID_ACCESS',
                description=f'User accessed {recent_access} media files in 1 minute',
                ip_address='0.0.0.0',
                severity='HIGH',
            )
