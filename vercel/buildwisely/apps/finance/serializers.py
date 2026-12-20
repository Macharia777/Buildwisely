from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import CertificatePayment, PaymentCertificate


class CertificatePaymentSerializer(serializers.ModelSerializer):
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True, default='')
    decided_by_name = serializers.CharField(source='decided_by.get_full_name', read_only=True, default='')

    class Meta:
        model = CertificatePayment
        fields = ('id', 'amount', 'method', 'paid_on', 'reference', 'paid_to', 'receipt', 'status', 'reason',
                  'recorded_by_name', 'decided_by_name', 'decided_at', 'created_at')
        read_only_fields = ('status', 'reason', 'decided_at', 'created_at')

    def validate_paid_on(self, value):
        # The server runs on UTC, so Kenya can already be one day ahead.
        if value > timezone.now().date() + timedelta(days=1):
            raise serializers.ValidationError('The payment date cannot be in the future.')
        return value

    def validate_reference(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        if attrs['method'] == 'CASH':
            if not attrs.get('receipt'):
                raise serializers.ValidationError({'detail': 'Add a photo or PDF of the receipt for a cash payment.'})
        elif not attrs.get('reference'):
            raise serializers.ValidationError({'detail': 'Enter the payment reference, such as the M-Pesa code.'})
        return attrs


class PaymentCertificateSerializer(serializers.ModelSerializer):
    # Live-computed fields — until the certificate is submitted
    gross = serializers.SerializerMethodField()
    retention_amount = serializers.SerializerMethodField()
    cumulative_net = serializers.SerializerMethodField()
    net_due = serializers.SerializerMethodField()
    previous_cumulative_net = serializers.SerializerMethodField()

    milestone_number = serializers.IntegerField(source='milestone.number', read_only=True, default=None)
    target_percent = serializers.DecimalField(
        source='milestone.target_percent', max_digits=5, decimal_places=2, read_only=True, default=None)
    certified_by_name = serializers.CharField(source='certified_by.get_full_name', read_only=True, default='')
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True, default='')

    payments = CertificatePaymentSerializer(many=True, read_only=True)
    paid_total = serializers.FloatField(read_only=True)
    left_to_pay = serializers.FloatField(read_only=True)
    photos = serializers.SerializerMethodField()

    def get_photos(self, obj):
        from apps.media_gallery.serializers import MediaFileSerializer
        return MediaFileSerializer(obj.photos.all(), many=True, context=self.context).data

    def validate_retention_percent(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError('Enter a percentage between 0 and 100.')
        return value

    class Meta:
        model = PaymentCertificate
        fields = [
            'id', 'project', 'certificate_number',
            'period_start', 'period_end',
            'retention_percent', 'notes', 'status',
            'milestone', 'milestone_number', 'target_percent', 'certified_percent',
            'submitted_at', 'certified_at', 'certified_by_name', 'approved_at', 'approved_by_name',
            'paid_at', 'return_reason', 'created_at', 'updated_at',
            # snapshot (null until SUBMITTED)
            'certified_gross', 'certified_retention_amount', 'certified_cumulative_net',
            # live-computed
            'gross', 'retention_amount', 'cumulative_net', 'net_due',
            'previous_cumulative_net',
            'payments', 'paid_total', 'left_to_pay', 'photos',
        ]
        read_only_fields = (
            'id', 'project', 'certificate_number', 'status', 'return_reason', 'certified_percent',
            'submitted_at', 'certified_at', 'approved_at', 'paid_at',
            'created_at', 'updated_at',
            'certified_gross', 'certified_retention_amount', 'certified_cumulative_net',
        )

    def _zero(self):
        return float(Decimal('0.00'))

    def get_gross(self, obj):
        if obj.is_frozen:
            return float(obj.certified_gross or 0)
        return float(obj.live_gross())

    def get_retention_amount(self, obj):
        if obj.is_frozen:
            return float(obj.certified_retention_amount or 0)
        gross = obj.live_gross()
        return float(gross * (obj.retention_percent / Decimal('100')))

    def get_cumulative_net(self, obj):
        if obj.is_frozen:
            return float(obj.certified_cumulative_net or 0)
        return float(obj.live_cumulative_net())

    def get_previous_cumulative_net(self, obj):
        return float(obj.previous_cumulative_net())

    def get_net_due(self, obj):
        if obj.is_frozen:
            cumulative_net = float(obj.certified_cumulative_net or 0)
        else:
            cumulative_net = float(obj.live_cumulative_net())
        prev = float(obj.previous_cumulative_net())
        return cumulative_net - prev
