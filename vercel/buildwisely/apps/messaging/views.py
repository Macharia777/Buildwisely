
"""Messaging viewsets."""
from rest_framework import viewsets, decorators, response, status, permissions
from django.utils import timezone
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer


class ConversationViewSet(viewsets.ModelViewSet):
    """Only returns conversations the requesting user participates in."""

    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Conversation.objects
            .filter(participants=self.request.user)
            .prefetch_related('participants', 'messages')
            .order_by('-updated_at')
        )

    def get_serializer_context(self):
        return {**super().get_serializer_context(), 'request': self.request}

    @decorators.action(detail=True, methods=['get'], url_path='messages')
    def messages(self, request, pk=None):
        conv = self.get_object()
        msgs = conv.messages.select_related('sender').order_by('created_at')
        return response.Response(MessageSerializer(msgs, many=True).data)

    @decorators.action(detail=True, methods=['post'], url_path='send')
    def send(self, request, pk=None):
        conv = self.get_object()
        # Accept 'message' (model field) OR 'content' (frontend alias)
        text = (request.data.get('message') or request.data.get('content') or '').strip()
        if not text:
            return response.Response({'detail': 'message is required.'}, status=status.HTTP_400_BAD_REQUEST)
        msg = Message.objects.create(conversation=conv, sender=request.user, message=text)
        Conversation.objects.filter(pk=conv.pk).update(updated_at=timezone.now())
        return response.Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        conv = self.get_object()
        conv.messages.filter(is_read=False).exclude(sender=request.user).update(
            is_read=True, read_at=timezone.now()
        )
        return response.Response({'detail': 'Marked as read.'})

    @decorators.action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        count = sum(c.get_unread_count(request.user) for c in self.get_queryset())
        return response.Response({'count': count})

    @decorators.action(detail=False, methods=['post'], url_path='create')
    def create_conversation(self, request):
        """
        Body: { participant_ids: [uuid, ...], project_id?: uuid }
        Creates (or returns existing) conversation between the listed users.
        """
        from apps.authentication.models import CustomUser

        participant_ids = request.data.get('participant_ids', [])
        project_id = request.data.get('project_id')

        users = list(CustomUser.objects.filter(id__in=participant_ids))
        if str(request.user.id) not in {str(u.id) for u in users}:
            users.append(request.user)

        kwargs = {}
        if project_id:
            from apps.projects.models import Project
            try:
                kwargs['project'] = Project.objects.get(pk=project_id)
            except Project.DoesNotExist:
                pass

        # Reuse existing conversation with the same participants + project
        if kwargs.get('project'):
            user_id_set = {str(u.id) for u in users}
            for conv in Conversation.objects.filter(project=kwargs['project']).prefetch_related('participants'):
                if {str(p.id) for p in conv.participants.all()} == user_id_set:
                    return response.Response(
                        ConversationSerializer(conv, context={'request': request}).data
                    )

        conv = Conversation.objects.create(**kwargs)
        conv.participants.set(users)
        return response.Response(
            ConversationSerializer(conv, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @decorators.action(detail=True, methods=['get'], url_path='attachments')
    def attachments(self, request, pk=None):
        conv = self.get_object()
        attachments = [m.attachments for m in conv.messages.all() if m.attachments]
        return response.Response({'attachments': attachments})


class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(
            conversation__participants=self.request.user
        ).select_related('conversation', 'sender')

    @decorators.action(detail=True, methods=['post'], url_path='read')
    def mark_read(self, request, pk=None):
        msg = self.get_object()
        msg.is_read = True
        msg.read_at = timezone.now()
        msg.save(update_fields=['is_read', 'read_at'])
        return response.Response({'detail': 'Message marked as read.'})
