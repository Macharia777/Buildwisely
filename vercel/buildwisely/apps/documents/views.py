
"""Document viewsets."""
from rest_framework import viewsets, decorators, response, status, permissions
from rest_framework.exceptions import PermissionDenied
from django.http import FileResponse
from .models import Document, DocumentCategory
from .serializers import DocumentSerializer, DocumentCategorySerializer


def _require_architect(user):
    role = str(getattr(user, 'role', '')).upper()
    if not (getattr(user, 'is_staff', False) or role in ('ARCHITECT', 'ADMIN')):
        raise PermissionDenied('Only architects can share documents with clients.')


class DocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for documents."""

    queryset = Document.objects.all().select_related('project', 'category', 'uploaded_by')
    serializer_class = DocumentSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.kwargs.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        query = self.request.query_params.get('q')
        if query:
            queryset = queryset.filter(title__icontains=query)
        return queryset

    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_id')
        file = self.request.FILES.get('file')
        kwargs = {'uploaded_by': self.request.user}
        if project_id:
            kwargs['project_id'] = project_id
        if getattr(self.request.user, 'role', '') == 'CLIENT':
            kwargs['shared_with_client'] = True  # Clients must see what they upload.
        if file:
            ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else 'bin'
            kwargs['file_type'] = ext
            kwargs['file_size'] = file.size
        serializer.save(**kwargs)

    @decorators.action(detail=False, methods=['post'], url_path='upload')
    def upload(self, request, project_id=None):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None, project_id=None):
        document = self.get_object()
        if not document.file:
            return response.Response({'detail': 'File not found.'}, status=status.HTTP_404_NOT_FOUND)
        return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.file.name)

    @decorators.action(detail=True, methods=['get'], url_path='versions')
    def versions(self, request, pk=None, project_id=None):
        document = self.get_object()
        versions = Document.objects.filter(parent_document=document.parent_document or document)
        serializer = self.get_serializer(versions, many=True)
        return response.Response(serializer.data)

    @decorators.action(detail=True, methods=['patch'], url_path='share',
                       permission_classes=[permissions.IsAuthenticated])
    def share(self, request, pk=None, project_id=None):
        """Toggle shared_with_client on a document. Architect/admin only."""
        _require_architect(request.user)
        document = self.get_object()
        shared = request.data.get('shared_with_client')
        if not isinstance(shared, bool):
            return response.Response(
                {'detail': 'shared_with_client must be a boolean.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        document.shared_with_client = shared
        document.save(update_fields=['shared_with_client'])
        return response.Response(DocumentSerializer(document).data)

    @decorators.action(detail=False, methods=['get'], url_path='search')
    def search(self, request, project_id=None):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return response.Response(serializer.data)

    @decorators.action(detail=False, methods=['post'], url_path='bulk-upload')
    def bulk_upload(self, request, project_id=None):
        files = request.FILES.getlist('files')
        created = []
        for file in files:
            data = request.data.copy()
            data['file'] = file
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            created.append(serializer.data)
        return response.Response(created, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=['post'], url_path='bulk-delete')
    def bulk_delete(self, request, project_id=None):
        ids = request.data.get('ids', [])
        queryset = self.get_queryset().filter(id__in=ids)
        deleted_count = queryset.count()
        queryset.delete()
        return response.Response({'deleted': deleted_count})


class DocumentCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for document categories."""

    queryset = DocumentCategory.objects.all()
    serializer_class = DocumentCategorySerializer
