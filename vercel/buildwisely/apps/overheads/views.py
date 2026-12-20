from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from apps.projects.models import Project
from .models import OverheadEntry
from .serializers import OverheadEntrySerializer


def _check_project_access(user, project):
    role = getattr(user, 'role', '')
    if role == 'MANAGER' and project.manager_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role == 'CLIENT' and project.client_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role not in ('MANAGER', 'CLIENT') and not getattr(user, 'is_staff', False):
        raise PermissionDenied('You are not allowed to access this project.')


class OverheadEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = OverheadEntrySerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        return OverheadEntry.objects.filter(project_id=self._project().id)

    def perform_create(self, serializer):
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
