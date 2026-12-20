from django.http import FileResponse
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.projects.models import Project
from .models import Contract
from .serializers import ContractSerializer


class ContractViewSet(viewsets.ModelViewSet):
    serializer_class = ContractSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return Contract.objects.filter(project_id=self.kwargs['project_id'])

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()

    @action(detail=True, methods=['post'], url_path='upload')
    def upload_file(self, request, project_id=None, pk=None):
        contract = self.get_object()
        f = request.FILES.get('file')
        if not f:
            return Response({'detail': 'No file provided.'}, status=400)
        if contract.file:
            contract.file.delete(save=False)
        contract.file = f
        contract.save(update_fields=['file', 'updated_at'])
        serializer = self.get_serializer(contract)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='download')
    def download_file(self, request, project_id=None, pk=None):
        contract = self.get_object()
        if not contract.file:
            return Response({'detail': 'No file attached.'}, status=404)
        try:
            return FileResponse(contract.file.open('rb'), as_attachment=True,
                                filename=contract.file.name.rsplit('/', 1)[-1])
        except FileNotFoundError:
            return Response({'detail': 'File not found on server.'}, status=404)
