"""Project viewsets."""
from django.db import transaction
from rest_framework import viewsets, permissions, decorators, response, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from .models import Project, ProjectMember
from .serializers import (
    ProjectListSerializer,
    ProjectDetailSerializer,
    ProjectCreateSerializer,
    ProjectUpdateSerializer,
    ProjectStatisticsSerializer,
    ManagementSerializer,
    SiteLocationSerializer,
    find_person,
)


class PublicStatsView(APIView):
    """Aggregate, non-sensitive project counts for the public marketing site."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Project.objects.all()
        return response.Response({
            'total_projects': qs.count(),
            'completed_projects': qs.filter(status=Project.Status.COMPLETED).count(),
            'in_progress_projects': qs.filter(status=Project.Status.IN_PROGRESS).count(),
            'active_clients': qs.values('client_id').distinct().count(),
        })


class ProjectViewSet(viewsets.ModelViewSet):
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'client', 'manager', 'budget_approval_status']
    search_fields = ['name', 'location']
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from core.project_access import projects_for
        qs = projects_for(self.request.user).select_related('client', 'manager').prefetch_related('members__user')
        from django.db.models import Case, When, IntegerField
        return qs.annotate(
            _status_order=Case(
                When(status='IN_PROGRESS', then=0),
                When(status='BUDGET_APPROVED', then=1),
                When(status='PENDING_BUDGET_APPROVAL', then=2),
                When(status='CHANGES_REQUESTED', then=3),
                When(status='PLANNING', then=4),
                default=9,
                output_field=IntegerField(),
            )
        ).order_by('_status_order', '-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return ProjectListSerializer
        if self.action in ['create']:
            return ProjectCreateSerializer
        if self.action in ['update', 'partial_update']:
            return ProjectUpdateSerializer
        return ProjectDetailSerializer

    def perform_create(self, serializer):
        if self.request.user.role not in ('MANAGER', 'CLIENT'):
            raise PermissionDenied('Only clients and managers can create projects.')
        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.role not in ('MANAGER', 'ADMIN'):
            raise PermissionDenied('Only the manager can delete a project.')
        instance.delete()

    def perform_update(self, serializer):
        instance = self.get_object()
        own = instance.management_route == Project.ManagementRoute.SELF
        if self.request.user.role not in ('MANAGER', 'ADMIN') and not (self.request.user.role == 'CLIENT' and own):
            raise PermissionDenied('Only the person running the project can edit it.')
        new_status = serializer.validated_data.get('status')
        if new_status == Project.Status.IN_PROGRESS and instance.budget_approval_status != Project.BudgetApprovalStatus.APPROVED:
            raise ValidationError('Project cannot move to IN_PROGRESS before initial budget approval.')
        serializer.save()

    @decorators.action(detail=True, methods=['post'], url_path='link-client')
    def link_client(self, request, pk=None):
        if request.user.role != 'MANAGER':
            return response.Response({'detail': 'Only the assigned manager can link a client.'}, status=403)
        project = self.get_object()
        client = find_person('CLIENT', request.data.get('client_email'))
        with transaction.atomic():
            linked = Project.objects.filter(pk=project.pk, manager=request.user, client__isnull=True).update(client=client)
            if not linked:
                raise ValidationError({'detail': 'This project already has a client.'})
        return response.Response({'client': str(client.pk)})

    @decorators.action(detail=True, methods=['post'], url_path='link-architect')
    def link_architect(self, request, pk=None):
        """Give one architect access to the project, replacing any earlier one."""
        from core.project_access import shares_work
        project = self.get_object()
        if request.user.role not in ('MANAGER', 'ADMIN') and not shares_work(request.user, project):
            return response.Response({'detail': 'Only the people running this project can link an architect.'}, status=403)
        architect = find_person('ARCHITECT', request.data.get('architect_email'))
        with transaction.atomic():
            project.members.filter(user__role='ARCHITECT').exclude(user=architect).delete()
            ProjectMember.objects.get_or_create(project=project, user=architect)
        return response.Response({'architect': {
            'id': str(architect.pk), 'name': architect.get_full_name(), 'email': architect.email,
        }})

    @decorators.action(detail=True, methods=['post'], url_path='link-manager')
    def link_manager(self, request, pk=None):
        """The client fills an empty manager place. Only an admin can replace a manager."""
        project = self.get_object()
        if request.user.role not in ('CLIENT', 'ADMIN'):
            raise PermissionDenied('Only the client or an admin can add a manager.')
        if project.management_route == Project.ManagementRoute.SELF:
            raise ValidationError({'detail': 'This project is self-managed. Change how it is managed first.'})
        manager = find_person('MANAGER', request.data.get('manager_email'))
        open_place = Project.objects.filter(pk=project.pk)
        if request.user.role == 'CLIENT':
            open_place = open_place.filter(manager__isnull=True)
        if not open_place.update(manager=manager):
            raise ValidationError({'detail': 'This project already has a manager. Ask an admin to change them.'})
        return response.Response({'manager': str(manager.pk)})

    @decorators.action(detail=True, methods=['get'], url_path='cost-summary')
    def cost_summary(self, request, pk=None):
        """Budget, work done, real cost and certificates, calculated once for every portal."""
        from core.utils import plain_numbers
        from .costs import cost_summary
        if request.user.role == 'ARCHITECT':
            raise PermissionDenied('Project costs are shared with the client and the manager only.')
        return response.Response(plain_numbers(cost_summary(self.get_object())))

    @staticmethod
    def _require_submitted(project):
        if project.budget_approval_status != Project.BudgetApprovalStatus.SUBMITTED:
            raise ValidationError({'detail': 'No submitted budget is waiting for a decision.'})

    @decorators.action(detail=True, methods=['post'])
    def submit_budget(self, request, pk=None):
        """Send the budget to the client, or confirm it when the client runs the costs."""
        from core.project_access import runs_area
        project = self.get_object()
        if not runs_area(request.user, project, 'costs'):
            return response.Response({'detail': 'Only the person running the budget can submit it.'}, status=403)
        if not project.client_id:
            raise ValidationError({'detail': 'Link a client before submitting a budget.'})
        approval = Project.BudgetApprovalStatus
        if project.budget_approval_status not in (approval.DRAFT, approval.CHANGES_REQUESTED):
            raise ValidationError({'detail': 'This budget was already submitted.'})
        if not project.budget_items.exists():
            raise ValidationError({'detail': 'Add budget items before submitting.'})
        if request.user.role == 'CLIENT':
            with transaction.atomic():
                project.approve_budget(request.user)
            return response.Response(ProjectDetailSerializer(project).data)
        project.status = Project.Status.PENDING_BUDGET_APPROVAL
        project.budget_approval_status = Project.BudgetApprovalStatus.SUBMITTED
        from django.utils import timezone
        project.budget_submitted_at = timezone.now()
        project.budget_rejection_comment = ''
        project.save(update_fields=['status', 'budget_approval_status', 'budget_submitted_at', 'budget_rejection_comment', 'updated_at'])
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['post'])
    def approve_budget(self, request, pk=None):
        project = self.get_object()
        if request.user.role != 'CLIENT' or project.client_id != request.user.id:
            return response.Response({'detail': 'Only assigned client can approve budget.'}, status=403)
        self._require_submitted(project)
        with transaction.atomic():
            project.approve_budget(request.user)
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['post'])
    def request_budget_changes(self, request, pk=None):
        project = self.get_object()
        if request.user.role != 'CLIENT' or project.client_id != request.user.id:
            return response.Response({'detail': 'Only assigned client can request changes.'}, status=403)
        self._require_submitted(project)
        comment = (request.data.get('comment') or '').strip()
        if not comment:
            raise ValidationError({'comment': 'Comment is required when requesting changes.'})
        from django.utils import timezone
        project.budget_approval_status = Project.BudgetApprovalStatus.CHANGES_REQUESTED
        project.status = Project.Status.CHANGES_REQUESTED
        project.budget_rejected_at = timezone.now()
        project.budget_rejection_comment = comment
        project.save(update_fields=['budget_approval_status', 'status', 'budget_rejected_at', 'budget_rejection_comment', 'updated_at'])
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['post'])
    def start_project(self, request, pk=None):
        from core.project_access import runs_area
        project = self.get_object()
        if not runs_area(request.user, project, 'site'):
            return response.Response({'detail': 'Only the person running the site can start the project.'}, status=403)
        if project.budget_approval_status != Project.BudgetApprovalStatus.APPROVED:
            raise ValidationError('Budget must be approved before starting project.')
        project.status = Project.Status.IN_PROGRESS
        project.save(update_fields=['status', 'updated_at'])
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['patch'], url_path='set-management-route')
    @transaction.atomic
    def set_management_route(self, request, pk=None):
        """Who runs the project. The client decides until the budget is approved, then only an admin."""
        from core.project_access import projects_for
        project = get_object_or_404(projects_for(request.user).select_for_update(of=('self',)), pk=pk)
        if request.user.role not in ('CLIENT', 'ADMIN'):
            return response.Response({'detail': 'Only the client can choose how the project is managed.'}, status=403)
        approval = Project.BudgetApprovalStatus
        if request.user.role == 'CLIENT' and project.budget_approval_status == approval.APPROVED:
            raise ValidationError({'detail': 'The budget is approved, so only an admin can change how this project is managed.'})
        choice = ManagementSerializer(data=request.data)
        choice.is_valid(raise_exception=True)
        route, areas, manager = (choice.validated_data[k] for k in ('management_route', 'client_areas', 'manager'))
        if manager and project.manager_id and manager.pk != project.manager_id and request.user.role != 'ADMIN':
            raise ValidationError({'detail': 'This project already has a manager. Ask an admin to change them.'})
        # Until somebody chooses, a project already works as contractor-managed.
        before = project.management_route or Project.ManagementRoute.CONTRACTOR
        changed = (route, areas) != (before, project.client_areas)
        if route == Project.ManagementRoute.SELF and project.payment_certificates.filter(payments__status='WAITING').exists():
            raise ValidationError({'detail': 'The manager still has to confirm a payment. Settle that first.'})
        if changed and project.budget_approval_status == approval.SUBMITTED:
            # Whoever runs the budget now has to send or confirm it again.
            project.budget_approval_status = approval.DRAFT
            project.status = Project.Status.DRAFT
            project.budget_submitted_at = None
        project.management_route = route
        project.client_areas = areas
        if route == Project.ManagementRoute.SELF:
            project.manager = None
        elif manager:
            project.manager = manager
        project.save()
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['patch'], url_path='set-site-location')
    def set_site_location(self, request, pk=None):
        """Site photos are checked against this, so the manager cannot move it."""
        project = self.get_object()
        if request.user.role not in ('CLIENT', 'ADMIN'):
            raise PermissionDenied('Only the client can set the site location.')
        if request.user.role == 'CLIENT' and project.payment_certificates.exclude(status='DRAFT').exists():
            raise ValidationError({'detail': 'A certificate was submitted, so only an admin can change the site location.'})
        form = SiteLocationSerializer(project, data=request.data)
        form.is_valid(raise_exception=True)
        form.save()
        return response.Response(form.data)

    @decorators.action(detail=True, methods=['get', 'put'], url_path='payment-details')
    def payment_details(self, request, pk=None):
        """How to pay the contractor. Only the manager writes it, and the client sees when it changed."""
        from django.utils import timezone
        project = self.get_object()
        if request.user.role not in ('CLIENT', 'MANAGER'):
            raise PermissionDenied('Payment details are shared between the client and the manager only.')
        if request.method == 'PUT':
            if request.user.role != 'MANAGER':
                raise PermissionDenied('Only the manager can change the payment details.')
            text = str(request.data.get('payment_details') or '').strip()
            if len(text) > 1000:
                raise ValidationError({'detail': 'Use 1,000 characters or fewer.'})
            if text != project.payment_details:
                project.payment_details, project.payment_details_changed_at = text, timezone.now()
                project.save(update_fields=['payment_details', 'payment_details_changed_at', 'updated_at'])
        return response.Response({
            'payment_details': project.payment_details, 'changed_at': project.payment_details_changed_at})

    @decorators.action(detail=True, methods=['patch'], url_path='set-overheads-allowance')
    def set_overheads_allowance(self, request, pk=None):
        project = self.get_object()
        from core.project_access import runs_area
        if request.user.role != 'ADMIN' and not runs_area(request.user, project, 'costs'):
            return response.Response({'detail': 'Only the person running the costs can set the overheads allowance.'}, status=403)
        from decimal import Decimal, InvalidOperation
        from rest_framework.exceptions import ValidationError
        raw = request.data.get('overheads_allowance')
        if raw is None or raw == '':
            # Explicit null/empty clears the allowance
            project.overheads_allowance = None
        else:
            try:
                value = Decimal(str(raw))
                if value < 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                raise ValidationError({'overheads_allowance': 'Must be a non-negative number.'})
            project.overheads_allowance = value
        project.save(update_fields=['overheads_allowance', 'updated_at'])
        return response.Response(ProjectDetailSerializer(project).data)

    @decorators.action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        serializer = ProjectStatisticsSerializer(data=self.get_object().get_statistics())
        serializer.is_valid(raise_exception=True)
        return response.Response(serializer.data)

    @decorators.action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        project = self.get_object()
        phases = project.phases.all().values('id', 'name', 'start_date', 'end_date', 'status')
        return response.Response({'timeline': list(phases)})

    @decorators.action(detail=False, methods=['get'], url_path='manager/(?P<manager_id>[^/.]+)')
    def by_manager(self, request, manager_id=None):
        return response.Response(ProjectListSerializer(self.get_queryset().filter(manager_id=manager_id), many=True).data)

    @decorators.action(detail=False, methods=['get'], url_path='client/(?P<client_id>[^/.]+)')
    def by_client(self, request, client_id=None):
        return response.Response(ProjectListSerializer(self.get_queryset().filter(client_id=client_id), many=True).data)
