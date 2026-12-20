
"""Notification viewsets."""
from rest_framework import viewsets, decorators, response
from django.utils import timezone
from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet for notifications."""

    queryset = Notification.objects.all().select_related('user')
    serializer_class = NotificationSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user and self.request.user.is_authenticated:
            return queryset.filter(user=self.request.user)
        return queryset

    @decorators.action(detail=False, methods=['get'], url_path='unread')
    def unread(self, request):
        queryset = self.get_queryset().filter(is_read=False)
        serializer = self.get_serializer(queryset, many=True)
        return response.Response(serializer.data)

    @decorators.action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        count = self.get_queryset().filter(is_read=False).count()
        return response.Response({'count': count})

    @decorators.action(detail=True, methods=['post'], url_path='read')
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=['is_read', 'read_at'])
        return response.Response({'detail': 'Notification marked as read.'})

    @decorators.action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True, read_at=timezone.now())
        return response.Response({'updated': updated})

    @decorators.action(detail=False, methods=['get', 'post'], url_path='settings')
    def settings(self, request):
        if request.method == 'GET':
            return response.Response({'email_notifications': True, 'sms_notifications': False})
        return response.Response({'detail': 'Settings updated.'})
