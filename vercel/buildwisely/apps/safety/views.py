from rest_framework import permissions, viewsets
from apps.projects.models import Project
from .models import NearMiss, AccidentReport, PPEIssue
from .serializers import NearMissSerializer, AccidentReportSerializer, PPEIssueSerializer


class NearMissViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = NearMissSerializer
    pagination_class   = None

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return NearMiss.objects.filter(
            project_id=self.kwargs['project_id']
        ).prefetch_related('photos')

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class AccidentReportViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = AccidentReportSerializer
    pagination_class   = None

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return AccidentReport.objects.filter(
            project_id=self.kwargs['project_id']
        ).prefetch_related('photos').select_related('labourer')

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class PPEIssueViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = PPEIssueSerializer
    pagination_class   = None

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return PPEIssue.objects.filter(
            project_id=self.kwargs['project_id']
        ).select_related('labourer')

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
