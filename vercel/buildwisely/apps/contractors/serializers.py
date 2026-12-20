from rest_framework import serializers
from .models import SubContractor


class SubContractorSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubContractor
        fields = [
            'id', 'project', 'name', 'trade_or_package', 'contact_person',
            'phone', 'email', 'contract_value', 'status', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')
