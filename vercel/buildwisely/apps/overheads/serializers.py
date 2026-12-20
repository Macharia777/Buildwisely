from rest_framework import serializers
from .models import OverheadEntry


class OverheadEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model  = OverheadEntry
        fields = [
            'id', 'project', 'category', 'description', 'amount',
            'expense_date', 'recurring', 'reference', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')
