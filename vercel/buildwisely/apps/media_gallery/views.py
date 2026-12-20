
"""Media gallery viewsets."""
from rest_framework import viewsets, decorators, response, status, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import MediaFile, MediaFolder, ShareLink, MediaAccessLog
from .serializers import MediaFileSerializer, MediaFolderSerializer, ShareLinkSerializer, MediaAccessLogSerializer


class MediaFileViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    """ViewSet for media files."""

    queryset = MediaFile.objects.all().select_related(
        'project', 'uploaded_by', 'phase_folder', 'boq_item', 'certificate', 'accepted_by')
    serializer_class = MediaFileSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.kwargs.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
            user = self.request.user
            if getattr(user, 'role', '') == 'CLIENT':
                queryset = queryset.filter(project__client=user)
            elif getattr(user, 'role', '') == 'MANAGER':
                queryset = queryset.filter(project__manager=user)
        file_type = self.request.query_params.get('type')
        if file_type:
            queryset = queryset.filter(file_type__iexact=file_type)
        phase_id = self.request.query_params.get('phase')
        if phase_id:
            queryset = queryset.filter(phase_id=phase_id)
        return queryset

    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_id')
        if project_id:
            serializer.save(project_id=project_id, uploaded_by=self.request.user)
        else:
            serializer.save(uploaded_by=self.request.user)

    LOCKED = {'detail': 'This photo supports a submitted certificate, so it can no longer be changed.'}

    def perform_update(self, serializer):
        photo = serializer.instance
        if photo.is_locked:
            raise ValidationError(self.LOCKED)
        changed_work = 'boq_item' in serializer.validated_data and serializer.validated_data['boq_item'] != photo.boq_item
        # The architect accepted it as proof of other work.
        serializer.save(**({'accepted_by': None, 'accepted_reason': ''} if changed_work else {}))

    def perform_destroy(self, instance):
        if instance.is_locked:
            raise ValidationError(self.LOCKED)
        instance.delete()

    @decorators.action(detail=True, methods=['post'])
    def accept(self, request, pk=None, project_id=None):
        """The architect accepts a photo that could not be verified, with a reason."""
        if request.user.role != 'ARCHITECT':
            raise PermissionDenied('Only the architect can accept a photo.')
        photo = self.get_object()
        if not photo.certificate_id or not photo.boq_item_id:
            raise ValidationError({'detail': 'This photo has not been added to a certificate.'})
        if photo.is_locked:
            raise ValidationError(self.LOCKED)
        if photo.proof_status() == 'VERIFIED':
            raise ValidationError({'detail': 'This photo is already verified.'})
        reason = str(request.data.get('reason') or '').strip()
        if not reason:
            raise ValidationError({'detail': 'Say why you accept this photo.'})
        photo.accepted_by = request.user
        photo.accepted_reason = reason
        photo.save(update_fields=['accepted_by', 'accepted_reason'])
        return response.Response(self.get_serializer(photo).data)

    @decorators.action(detail=False, methods=['post'], url_path='images')
    def upload_image(self, request, project_id=None):
        data = request.data.copy()
        data['file_type'] = MediaFile.FileType.IMAGE
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=['post'], url_path='videos')
    def upload_video(self, request, project_id=None):
        data = request.data.copy()
        data['file_type'] = MediaFile.FileType.VIDEO
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=['post'], url_path='upload-chunk')
    def upload_chunk(self, request, project_id=None):
        return response.Response({'detail': 'Chunk received.'}, status=status.HTTP_200_OK)

    @decorators.action(detail=False, methods=['post'], url_path='complete-upload')
    def complete_upload(self, request, project_id=None):
        return response.Response({'detail': 'Upload completed.'}, status=status.HTTP_200_OK)

    @decorators.action(detail=False, methods=['get'], url_path='timeline')
    def timeline(self, request, project_id=None):
        queryset = self.get_queryset().order_by('-uploaded_at')
        serializer = self.get_serializer(queryset, many=True)
        return response.Response(serializer.data)

    @decorators.action(detail=False, methods=['get'], url_path='category/(?P<category>[^/.]+)')
    def by_category(self, request, project_id=None, category=None):
        queryset = self.get_queryset()
        return response.Response(self.get_serializer(queryset, many=True).data)

    @decorators.action(detail=True, methods=['get'], url_path='thumbnail')
    def thumbnail(self, request, pk=None, project_id=None):
        media_file = self.get_object()
        if not media_file.thumbnail:
            return response.Response({'detail': 'Thumbnail not found.'}, status=status.HTTP_404_NOT_FOUND)
        return response.Response({'thumbnail_url': media_file.thumbnail.url})

    @decorators.action(detail=False, methods=['post'], url_path='bulk-delete')
    def bulk_delete(self, request, project_id=None):
        ids = request.data.get('ids', [])
        queryset = self.get_queryset().filter(id__in=ids)
        if any(photo.is_locked for photo in queryset):
            raise ValidationError(self.LOCKED)
        deleted = queryset.count()
        queryset.delete()
        return response.Response({'deleted': deleted})


class MediaFolderViewSet(viewsets.ModelViewSet):
    """ViewSet for media folders."""

    queryset = MediaFolder.objects.all().select_related('project', 'phase')
    serializer_class = MediaFolderSerializer


class ShareLinkViewSet(viewsets.ModelViewSet):
    """ViewSet for share links."""

    queryset = ShareLink.objects.all()
    serializer_class = ShareLinkSerializer


class MediaAccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for media access logs."""

    queryset = MediaAccessLog.objects.all()
    serializer_class = MediaAccessLogSerializer
