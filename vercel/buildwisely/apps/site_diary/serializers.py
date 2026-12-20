from rest_framework import serializers
from .models import DailySiteReport


class DailySiteReportSerializer(serializers.ModelSerializer):
    photo_ids    = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    photos_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = DailySiteReport
        fields = [
            'id', 'project', 'date',
            'weather', 'weather_notes', 'workable',
            'manpower_count', 'work_done',
            'equipment_on_site', 'deliveries', 'issues', 'visitors',
            'recorded_by',
            'photo_ids', 'photos_detail',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'photos_detail', 'created_at', 'updated_at')

    def get_photos_detail(self, obj):
        return [
            {
                'id': str(mf.id),
                'file': mf.file.url if mf.file else None,
                'thumbnail': mf.thumbnail.url if mf.thumbnail else None,
                'file_type': mf.file_type,
            }
            for mf in obj.photos.all()
        ]

    def validate(self, attrs):
        # Duplicate-date guard: clean 400, not 500 from DB unique constraint.
        # On update, exclude the current instance from the check.
        project = self.context['view']._project()
        date    = attrs.get('date')
        if date:
            qs = DailySiteReport.objects.filter(project=project, date=date)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'date': 'A site diary report for this date already exists.'}
                )
        return attrs

    def create(self, validated_data):
        ids      = validated_data.pop('photo_ids', [])
        instance = super().create(validated_data)
        if ids:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance

    def update(self, instance, validated_data):
        ids      = validated_data.pop('photo_ids', None)
        instance = super().update(instance, validated_data)
        if ids is not None:
            from apps.media_gallery.models import MediaFile
            instance.photos.set(MediaFile.objects.filter(id__in=ids))
        return instance
