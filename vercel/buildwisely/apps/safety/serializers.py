from rest_framework import serializers
from .models import NearMiss, AccidentReport, PPEIssue


def _media_detail(obj):
    return [
        {
            'id': str(mf.id),
            'file': mf.file.url if mf.file else None,
            'thumbnail': mf.thumbnail.url if mf.thumbnail else None,
            'file_type': mf.file_type,
        }
        for mf in obj.photos.all()
    ]


class NearMissSerializer(serializers.ModelSerializer):
    photo_ids          = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    photos_detail      = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = NearMiss
        fields = [
            'id', 'project', 'date', 'location', 'description',
            'hazard_type', 'severity_potential', 'action_taken',
            'reported_by', 'status',
            'photo_ids', 'photos_detail',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'photos_detail', 'created_at', 'updated_at')

    def get_photos_detail(self, obj):
        return _media_detail(obj)

    def create(self, validated_data):
        ids = validated_data.pop('photo_ids', [])
        instance = super().create(validated_data)
        if ids:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance

    def update(self, instance, validated_data):
        ids = validated_data.pop('photo_ids', None)
        instance = super().update(instance, validated_data)
        if ids is not None:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance


class AccidentReportSerializer(serializers.ModelSerializer):
    photo_ids     = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    photos_detail = serializers.SerializerMethodField(read_only=True)
    labourer_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = AccidentReport
        fields = [
            'id', 'project', 'date', 'time', 'location', 'description',
            'injured_party', 'labourer', 'labourer_name',
            'injury_type', 'severity',
            'immediate_action', 'root_cause', 'corrective_action',
            'reported_by', 'status',
            'photo_ids', 'photos_detail',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'labourer_name', 'photos_detail', 'created_at', 'updated_at')

    def get_photos_detail(self, obj):
        return _media_detail(obj)

    def get_labourer_name(self, obj) -> str | None:
        return obj.labourer.name if obj.labourer_id else None

    def create(self, validated_data):
        ids = validated_data.pop('photo_ids', [])
        instance = super().create(validated_data)
        if ids:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance

    def update(self, instance, validated_data):
        ids = validated_data.pop('photo_ids', None)
        instance = super().update(instance, validated_data)
        if ids is not None:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance


class PPEIssueSerializer(serializers.ModelSerializer):
    labourer_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = PPEIssue
        fields = [
            'id', 'project', 'item_type', 'issued_to', 'labourer', 'labourer_name',
            'quantity', 'issue_date', 'condition', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'labourer_name', 'created_at', 'updated_at')

    def get_labourer_name(self, obj) -> str | None:
        return obj.labourer.name if obj.labourer_id else None
