"""Media gallery serializers."""
from rest_framework import serializers
from .models import MediaFile, MediaFolder, FolderPermission, ShareLink, MediaAccessLog


def is_photo(file):
    from PIL import Image
    try:
        Image.open(file).verify()
    except Exception:  # Pillow raises many kinds of error for broken files.
        return False
    file.seek(0)
    return True


class MediaFileSerializer(serializers.ModelSerializer):
    """Serializer for media files. Where and when a photo was taken is fixed on upload."""

    EDITABLE = ('caption', 'phase', 'boq_item')

    proof_status = serializers.CharField(read_only=True)
    distance_m = serializers.IntegerField(read_only=True)
    boq_item_description = serializers.CharField(source='boq_item.item_description', read_only=True, default='')
    accepted_by_name = serializers.CharField(source='accepted_by.get_full_name', read_only=True, default='')
    certificate_status = serializers.CharField(source='certificate.status', read_only=True, default=None)

    file_url = serializers.SerializerMethodField(read_only=True)

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url if obj.file else None

    class Meta:
        model = MediaFile
        fields = '__all__'
        read_only_fields = ['uploaded_by', 'project', 'phase_folder', 'file_size', 'width', 'height',
                            'is_watermarked', 'metadata_stripped', 'uploaded_at', 'download_count', 'view_count',
                            'certificate', 'accepted_by', 'accepted_reason']

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            for name, field in fields.items():
                if name not in self.EDITABLE:
                    field.read_only = True
                    field.required = False
        return fields

    def validate(self, attrs):
        if attrs.get('captured_live') and not is_photo(attrs.get('file')):
            raise serializers.ValidationError({'detail': 'This is not a photo. Take it again.'})
        project = attrs.get('project') or getattr(self.instance, 'project', None)
        phase_folder = attrs.get('phase_folder') or getattr(self.instance, 'phase_folder', None)
        if phase_folder and project and phase_folder.project_id != project.id:
            raise serializers.ValidationError('Selected phase folder must belong to the same project.')
        return attrs


class MediaFolderSerializer(serializers.ModelSerializer):
    """Serializer for media folders."""

    class Meta:
        model = MediaFolder
        fields = '__all__'


class FolderPermissionSerializer(serializers.ModelSerializer):
    """Serializer for folder permissions."""

    class Meta:
        model = FolderPermission
        fields = '__all__'


class ShareLinkSerializer(serializers.ModelSerializer):
    """Serializer for share links."""

    class Meta:
        model = ShareLink
        fields = '__all__'


class MediaAccessLogSerializer(serializers.ModelSerializer):
    """Serializer for media access logs."""

    class Meta:
        model = MediaAccessLog
        fields = '__all__'
