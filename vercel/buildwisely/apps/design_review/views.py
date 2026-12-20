from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from apps.projects.models import Project
from .models import DesignReview
from .serializers import DesignReviewSerializer


def _require_architect(user):
    role = str(getattr(user, 'role', '')).upper()
    if not (getattr(user, 'is_staff', False) or role in ('ARCHITECT', 'ADMIN')):
        raise PermissionDenied('Only architects can perform this action.')


def _check_project_access(user, project):
    role = getattr(user, 'role', '')
    if role == 'MANAGER' and project.manager_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role == 'CLIENT' and project.client_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    # TODO: scope architect to assigned project via architect FK on Project (future)
    if role not in ('MANAGER', 'CLIENT', 'ARCHITECT') and not getattr(user, 'is_staff', False):
        raise PermissionDenied('You are not allowed to access this project.')


class DesignReviewViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = DesignReviewSerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        return DesignReview.objects.filter(project_id=self._project().id)

    def perform_create(self, serializer):
        _require_architect(self.request.user)
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        _require_architect(self.request.user)
        serializer.save()

    def perform_destroy(self, instance):
        _require_architect(self.request.user)
        instance.delete()
