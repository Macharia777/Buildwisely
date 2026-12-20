from rest_framework import permissions, viewsets
from apps.projects.models import Project
from .models import DailySiteReport
from .serializers import DailySiteReportSerializer


class DailySiteReportViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = DailySiteReportSerializer
    pagination_class   = None

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return DailySiteReport.objects.filter(
            project_id=self.kwargs['project_id']
        ).prefetch_related('photos')

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
