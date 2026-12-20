from rest_framework import serializers
from .models import Labourer, SignInRecord, WagePayment


class LabourerSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Labourer
        fields = [
            'id', 'project', 'name', 'national_id', 'phone',
            'next_of_kin_name', 'next_of_kin_phone', 'trade', 'labour_type',
            'active', 'notes', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')


class SignInRecordSerializer(serializers.ModelSerializer):
    labourer_name = serializers.SerializerMethodField()

    class Meta:
        model  = SignInRecord
        fields = [
            'id', 'labourer', 'labourer_name', 'project', 'date',
            'signed_in', 'signature_data', 'recorded_by', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')

    def get_labourer_name(self, obj):
        return obj.labourer.name

    def validate(self, data):
        labourer = data.get('labourer', getattr(self.instance, 'labourer', None))
        date     = data.get('date',     getattr(self.instance, 'date',     None))
        if labourer and date:
            qs = SignInRecord.objects.filter(labourer=labourer, date=date)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    f'{labourer.name} already has a sign-in record for {date}.'
                )
        return data


class WagePaymentSerializer(serializers.ModelSerializer):
    labourer_name = serializers.SerializerMethodField()
    labour_type   = serializers.SerializerMethodField()

    class Meta:
        model  = WagePayment
        fields = [
            'id', 'labourer', 'labourer_name', 'labour_type', 'project',
            'amount', 'period_from', 'period_to', 'payment_date',
            'status', 'mode', 'notes', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')

    def get_labourer_name(self, obj):
        return obj.labourer.name

    def get_labour_type(self, obj):
        return obj.labourer.labour_type
