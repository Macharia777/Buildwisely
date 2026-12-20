from rest_framework import serializers
from .models import PaymentSheetEntry


class PaymentSheetEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentSheetEntry
        fields = [
            'id', 'project', 'payee_name', 'amount', 'payment_mode',
            'payment_date', 'reference', 'status', 'notes',
            'related_certificate', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')
