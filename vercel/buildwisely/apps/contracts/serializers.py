from rest_framework import serializers
from .models import Contract


class ContractSerializer(serializers.ModelSerializer):
    file_name = serializers.SerializerMethodField(read_only=True)
    file_url  = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Contract
        fields = [
            'id', 'project', 'reference', 'title', 'contract_type', 'party',
            'contract_value', 'date_signed', 'commencement_date', 'completion_date',
            'status', 'file', 'file_name', 'file_url', 'notes', 'recorded_by',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'file_name', 'file_url', 'created_at', 'updated_at')

    def get_file_name(self, obj):
        if obj.file:
            return obj.file.name.rsplit('/', 1)[-1]
        return None

    def get_file_url(self, obj):
        if not obj.file:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url
