from rest_framework import permissions, viewsets
from apps.projects.models import Project
from .models import Risk
from .serializers import RiskSerializer


class RiskViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = RiskSerializer

    def _project(self):
        return Project.objects.get(id=self.kwargs['project_id'])

    def get_queryset(self):
        return Risk.objects.filter(project_id=self.kwargs['project_id'])

    def perform_create(self, serializer):
        project = self._project()
        serializer.save(project=project)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
