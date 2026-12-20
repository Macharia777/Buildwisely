from rest_framework import serializers
from .models import QAChecklist, QAItem


class QAItemSerializer(serializers.ModelSerializer):
    media_file_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    media_files_detail = serializers.SerializerMethodField()

    class Meta:
        model = QAItem
        fields = [
            'id', 'checklist', 'description', 'result', 'comment', 'order',
            'media_file_ids', 'media_files_detail', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'checklist', 'created_at', 'updated_at')

    def get_media_files_detail(self, obj):
        return [
            {
                'id': str(mf.id),
                'file': mf.file.url if mf.file else None,
                'thumbnail': mf.thumbnail.url if mf.thumbnail else None,
                'file_type': mf.file_type,
            }
            for mf in obj.media_files.all()
        ]

    def create(self, validated_data):
        media_ids = validated_data.pop('media_file_ids', [])
        item = super().create(validated_data)
        if media_ids:
            from apps.media_gallery.models import MediaFile
            item.media_files.set(MediaFile.objects.filter(id__in=media_ids))
        return item

    def update(self, instance, validated_data):
        media_ids = validated_data.pop('media_file_ids', None)
        instance = super().update(instance, validated_data)
        if media_ids is not None:
            from apps.media_gallery.models import MediaFile
            instance.media_files.set(MediaFile.objects.filter(id__in=media_ids))
        return instance


class QAChecklistSerializer(serializers.ModelSerializer):
    items      = serializers.SerializerMethodField()
    phase_name = serializers.SerializerMethodField()

    class Meta:
        model = QAChecklist
        fields = [
            'id', 'project', 'title', 'phase', 'phase_name', 'boq_item',
            'inspector_name', 'status', 'notes', 'items', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')

    def get_items(self, obj):
        return QAItemSerializer(obj.items.all(), many=True).data

    def get_phase_name(self, obj):
        return obj.phase.name if obj.phase_id else None
