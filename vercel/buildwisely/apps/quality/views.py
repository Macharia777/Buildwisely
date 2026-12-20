from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from apps.projects.models import Project
from .models import QAChecklist, QAItem
from .serializers import QAChecklistSerializer, QAItemSerializer


def _check_project_access(user, project):
    role = getattr(user, 'role', '')
    if role == 'MANAGER' and project.manager_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role == 'CLIENT' and project.client_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role not in ('MANAGER', 'CLIENT') and not getattr(user, 'is_staff', False):
        raise PermissionDenied('You are not allowed to access this project.')


class QAChecklistViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = QAChecklistSerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        return (
            QAChecklist.objects
            .filter(project_id=self._project().id)
            .prefetch_related('items__media_files', 'phase')
            .select_related('phase')
        )

    def perform_create(self, serializer):
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class QAItemViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = QAItemSerializer

    def _checklist(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return QAChecklist.objects.get(id=self.kwargs['checklist_id'], project_id=project.id)

    def get_queryset(self):
        return (
            QAItem.objects
            .filter(checklist_id=self._checklist().id)
            .prefetch_related('media_files')
        )

    def perform_create(self, serializer):
        serializer.save(checklist_id=self._checklist().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
