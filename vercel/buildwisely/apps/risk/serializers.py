from rest_framework import serializers
from .models import Risk


class RiskSerializer(serializers.ModelSerializer):
    severity = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = Risk
        fields = [
            'id', 'project', 'title', 'description', 'category',
            'likelihood', 'impact', 'severity',
            'mitigation', 'owner', 'status', 'date_identified',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'project', 'severity', 'created_at', 'updated_at']

    def get_severity(self, obj) -> str:
        return obj.severity
