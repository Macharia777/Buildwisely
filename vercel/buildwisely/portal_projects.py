"""Project and message endpoints for the public portals.

The permission rules live in core/project_access.py, shared with the local API.
This file only limits what the public site returns about people.
"""
from rest_framework import permissions, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404

from apps.authentication.permissions import IsAdmin
from apps.authentication.views import UserViewSet
from apps.messaging.views import ConversationViewSet
from apps.projects.models import Project
from apps.projects.serializers import ArchitectField
from apps.projects.views import ProjectViewSet
from core.project_access import projects_for


class ProjectSummary(serializers.ModelSerializer):
    architect = ArchitectField()

    class Meta:
        model = Project
        fields = ("id", "name", "description", "location", "status", "completion_percentage",
                  "start_date", "expected_end_date", "total_budget", "current_phase_id",
                  "management_route", "client_areas", "budget_approval_status", "budget_rejection_comment",
                  "budget_submitted_at", "budget_approved_at", "approved_initial_budget_total",
                  "overheads_allowance", "manager", "client", "architect",
                  "site_latitude", "site_longitude", "site_radius_m")


class PortalProjects(ProjectViewSet):
    filter_backends = []

    @property
    def is_admin(self):
        return getattr(self.request.user, "role", "") == "ADMIN"

    def get_serializer_class(self):
        if self.is_admin or self.action == "create":
            return super().get_serializer_class()
        return ProjectSummary

    def paginate_queryset(self, queryset):
        return super().paginate_queryset(queryset) if self.is_admin else None

    def partial_update(self, request, *args, **kwargs):
        if not self.is_admin:
            raise PermissionDenied()
        return super().partial_update(request, *args, **kwargs)

    def finalize_response(self, request, response, *args, **kwargs):
        # The original workflow actions return nested local user profiles.
        # Keep the same minimal account references as in the portfolio.
        if response.status_code == 200 and isinstance(response.data, dict) and not self.is_admin:
            for key in ("client", "manager"):
                if isinstance(response.data.get(key), dict):
                    response.data[key] = response.data[key]["id"]
            response.data.pop("members", None)
        return super().finalize_response(request, response, *args, **kwargs)


class PortalUsers(UserViewSet):
    """Only admins may look people up on the public site."""

    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsAdmin()]


class PortalConversations(ConversationViewSet):
    def get_queryset(self):
        return super().get_queryset().filter(project__in=projects_for(self.request.user))

    def create_conversation(self, request):
        project = get_object_or_404(projects_for(request.user), pk=request.data.get("project_id"))
        other = project.client_id if request.user.role == "MANAGER" else project.manager_id
        if not other or request.user.role not in ("MANAGER", "CLIENT") or request.data.get("participant_ids") != [str(other)]:
            raise PermissionDenied()
        return super().create_conversation(request)
