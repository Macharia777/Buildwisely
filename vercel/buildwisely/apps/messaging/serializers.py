"""Messaging serializers."""
from rest_framework import serializers
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for messages."""

    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = '__all__'
        read_only_fields = ('id', 'conversation', 'sender', 'is_read', 'read_at', 'created_at')

    def get_sender_name(self, obj):
        return obj.sender.get_full_name() or obj.sender.email


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for conversations."""

    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_last_message(self, obj):
        msg = obj.messages.order_by('-created_at').first()
        if not msg:
            return None
        return {
            'content':    msg.message,
            'created_at': msg.created_at,
            'sender':     str(msg.sender_id),
        }

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
