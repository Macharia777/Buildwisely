from rest_framework import serializers
from .models import CommunicationLog


class CommunicationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = CommunicationLog
        fields = [
            'id', 'project', 'date', 'direction', 'comm_type',
            'party', 'subject', 'summary', 'reference',
            'is_commitment', 'follow_up_required', 'follow_up_notes',
            'recorded_by', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'project', 'created_at', 'updated_at']
