from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from apps.projects.models import Project
from .models import SubContractor
from .serializers import SubContractorSerializer


class SubContractorViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SubContractorSerializer

    def _project(self):
        project_id = self.kwargs.get('project_id')
        project = Project.objects.get(id=project_id)
        user = self.request.user
        role = getattr(user, 'role', '')
        if role == 'MANAGER' and project.manager_id != user.id:
            raise PermissionDenied('You are not allowed to access this project.')
        if role == 'CLIENT' and project.client_id != user.id:
            raise PermissionDenied('You are not allowed to access this project.')
        if role not in ('MANAGER', 'CLIENT') and not getattr(user, 'is_staff', False):
            raise PermissionDenied('You are not allowed to access this project.')
        return project

    def get_queryset(self):
        project = self._project()
        return SubContractor.objects.filter(project_id=project.id)

    def perform_create(self, serializer):
        project = self._project()
        serializer.save(project_id=project.id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
