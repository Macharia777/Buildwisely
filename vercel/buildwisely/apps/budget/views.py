"""Budget viewsets."""
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import decorators, response, status, viewsets, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from apps.projects.models import Project
from core.project_access import client_runs
from .models import BOQItem, BudgetItem, Expense
from .serializers import BOQItemSerializer, BudgetItemSerializer, ExpenseSerializer


def _user_can_access_project(user, project):
    if getattr(user, 'role', '') == 'MANAGER':
        return project.manager_id == user.id
    if getattr(user, 'role', '') == 'CLIENT':
        return project.client_id == user.id
    return getattr(user, 'is_staff', False)


def require_client(user, project):
    if user.role != 'CLIENT' or project.client_id != user.id:
        raise PermissionDenied('Only the project client can decide this.')


def required_comment(request):
    comment = (request.data.get('comment') or '').strip()
    if not comment:
        raise ValidationError({'detail': 'Add a comment so the manager knows what to change.'})
    return comment


class ProjectAccessMixin:
    permission_classes = [permissions.IsAuthenticated]

    def _project(self):
        project_id = self.kwargs.get('project_id')
        if not project_id:
            return None
        project = Project.objects.get(id=project_id)
        if not _user_can_access_project(self.request.user, project):
            raise PermissionDenied('You are not allowed to access this project.')
        return project


class BudgetItemViewSet(ProjectAccessMixin, viewsets.ModelViewSet):
    queryset = BudgetItem.objects.all().select_related('project')
    serializer_class = BudgetItemSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        project = self._project()
        return queryset.filter(project_id=project.id) if project else queryset

    def _require_not_submitted(self, project):
        # The client must decide on exactly what was sent.
        if project.budget_approval_status == Project.BudgetApprovalStatus.SUBMITTED:
            raise ValidationError({'detail': 'The budget is with the client. Wait for their decision before changing it.'})

    def perform_create(self, serializer):
        project = self._project()
        self._require_not_submitted(project)
        serializer.save(project_id=project.id)

    def perform_update(self, serializer):
        self._require_not_submitted(serializer.instance.project)
        approved = serializer.instance.project.budget_approval_status == Project.BudgetApprovalStatus.APPROVED
        if approved and serializer.instance.status == BudgetItem.Status.PENDING_APPROVAL:
            raise ValidationError({'detail': 'This item is with the client.'})
        # Individual item locking is enforced by BudgetItemSerializer.validate()
        serializer.save()

    def perform_destroy(self, instance):
        self._require_not_submitted(instance.project)
        if instance.is_locked:
            raise ValidationError({'detail': 'Approved items cannot be deleted.'})
        instance.delete()

    @decorators.action(detail=True, methods=['post'], url_path='submit-for-approval')
    def submit_for_approval(self, request, pk=None, project_id=None):
        """Send one item, added after the budget was approved, to the client.

        When the client runs the costs, sending it confirms it.
        """
        item = self.get_object()
        if item.project.budget_approval_status != Project.BudgetApprovalStatus.APPROVED:
            raise ValidationError({'detail': 'Submit the whole budget first.'})
        if item.status not in (BudgetItem.Status.DRAFT, BudgetItem.Status.REJECTED):
            raise ValidationError({'detail': 'This item was already sent.'})
        item.client_comment = ''
        if client_runs(item.project, 'costs'):
            return self._confirm(item)
        item.status = BudgetItem.Status.PENDING_APPROVAL
        item.save(update_fields=['status', 'client_comment', 'updated_at'])
        return response.Response(self.get_serializer(item).data)

    @decorators.action(detail=True, methods=['post'])
    @transaction.atomic
    def approve(self, request, pk=None, project_id=None):
        return self._confirm(self._awaiting_client())

    @transaction.atomic
    def _confirm(self, item):
        now = timezone.now()
        item.status = BudgetItem.Status.APPROVED_LOCKED
        item.is_locked = True
        item.locked_at = item.client_approved_at = now
        item.client_approved_by = self.request.user
        item.save()
        project = item.project
        project.total_budget = project.approved_budget_total
        project.save(update_fields=['total_budget', 'updated_at'])
        return response.Response(self.get_serializer(item).data)

    @decorators.action(detail=True, methods=['post'])
    @transaction.atomic
    def reject(self, request, pk=None, project_id=None):
        item = self._awaiting_client()
        item.status = BudgetItem.Status.REJECTED
        item.client_comment = required_comment(request)
        item.save(update_fields=['status', 'client_comment', 'updated_at'])
        return response.Response(self.get_serializer(item).data)

    def _awaiting_client(self):
        item = get_object_or_404(self.get_queryset().select_for_update(of=('self',)), pk=self.kwargs['pk'])
        require_client(self.request.user, item.project)
        approved = Project.BudgetApprovalStatus.APPROVED
        if item.status != BudgetItem.Status.PENDING_APPROVAL or item.project.budget_approval_status != approved:
            raise ValidationError({'detail': 'This item is not waiting for a decision.'})
        return item


class ExpenseViewSet(ProjectAccessMixin, viewsets.ModelViewSet):
    """Actual costs against approved budget items. Corrected by deleting and recording again."""

    queryset = Expense.objects.all().select_related('project', 'budget_item').order_by('-expense_date', '-created_at')
    serializer_class = ExpenseSerializer
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        project = self._project()
        return queryset.filter(project_id=project.id) if project else queryset

    @transaction.atomic
    def perform_create(self, serializer):
        project = self._project()
        item = BudgetItem.objects.select_for_update().get(pk=serializer.validated_data['budget_item'].pk)
        if item.project_id != project.id or not item.is_locked:
            raise ValidationError({'detail': 'The client must approve this budget item before costs are recorded.'})
        within_budget = item.accepted_spend() + serializer.validated_data['amount'] <= item.budgeted_amount
        # A client running the costs has nobody else to ask, so overspend counts at once.
        counts = within_budget or client_runs(project, 'costs')
        status_value = Expense.ApprovalStatus.ACCEPTED if counts else Expense.ApprovalStatus.PENDING
        serializer.save(project_id=project.id, paid_by=self.request.user, category=item.category,
                        approval_status=status_value)
        item.update_actual()

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.decided_at and instance.approval_status == Expense.ApprovalStatus.ACCEPTED:
            raise ValidationError({'detail': 'The client approved this cost, so it cannot be deleted.'})
        item = instance.budget_item
        instance.delete()
        if item:
            item.update_actual()

    @decorators.action(detail=True, methods=['post'])
    def approve(self, request, pk=None, project_id=None):
        return self._decide(Expense.ApprovalStatus.ACCEPTED, (request.data.get('comment') or '').strip())

    @decorators.action(detail=True, methods=['post'])
    def reject(self, request, pk=None, project_id=None):
        return self._decide(Expense.ApprovalStatus.REJECTED, required_comment(request))

    @transaction.atomic
    def _decide(self, decision, comment):
        expense = get_object_or_404(self.get_queryset().select_for_update(of=('self',)), pk=self.kwargs['pk'])
        require_client(self.request.user, expense.project)
        if expense.approval_status != Expense.ApprovalStatus.PENDING:
            raise ValidationError({'detail': 'This cost is not waiting for a decision.'})
        expense.approval_status = decision
        expense.client_comment = comment
        expense.approved_by = self.request.user
        expense.decided_at = timezone.now()
        expense.save()
        if expense.budget_item:
            expense.budget_item.update_actual()
        return response.Response(self.get_serializer(expense).data)


class BOQItemViewSet(ProjectAccessMixin, viewsets.ModelViewSet):
    queryset = BOQItem.objects.all().select_related('project')
    serializer_class = BOQItemSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        project = self._project()
        return queryset.filter(project_id=project.id) if project else queryset

    def _require_open_boq(self):
        """Certificates are measured against the BOQ, so its plan freezes once one is submitted."""
        if self._project().payment_certificates.exclude(status='DRAFT').exists():
            raise ValidationError({'detail': 'The BOQ is locked because a certificate was submitted. Record changes as a variation.'})

    def perform_create(self, serializer):
        self._require_open_boq()
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        planned = ('estimated_quantity', 'unit_rate', 'unit', 'item_description')
        data = serializer.validated_data
        if any(f in data and data[f] != getattr(serializer.instance, f) for f in planned):
            self._require_open_boq()
        serializer.save()

    def perform_destroy(self, instance):
        self._require_open_boq()
        instance.delete()

    @decorators.action(detail=False, methods=['post'], url_path='bulk-import')
    def bulk_import(self, request, *args, **kwargs):
        self._require_open_boq()
        project = self._project()
        items_data = request.data.get('items', [])
        if not items_data:
            return response.Response(
                {'detail': 'No items provided.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate all rows first — fail fast before touching the DB
        row_errors = []
        valid_serializers = []
        for idx, row in enumerate(items_data):
            s = self.get_serializer(data=row)
            if s.is_valid():
                valid_serializers.append(s)
            else:
                row_errors.append({'row': idx, 'errors': s.errors})

        if row_errors:
            return response.Response(
                {'detail': 'Validation failed — nothing was saved.', 'errors': row_errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Atomically save all valid rows
        created = []
        with transaction.atomic():
            for s in valid_serializers:
                s.save(project_id=project.id)
                created.append(s.data)

        return response.Response(
            {'created': len(created), 'items': created},
            status=status.HTTP_201_CREATED,
        )


class ProjectBudgetViewSet(ProjectAccessMixin, viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def _items_queryset(self, project_id):
        project = self._project()
        return BudgetItem.objects.filter(project_id=project.id if project else project_id)

    @decorators.action(detail=False, methods=['get'], url_path='overview')
    def overview(self, request, project_id=None):
        project = self._project()
        items = self._items_queryset(project_id)
        budgeted = items.aggregate(total=Sum('budgeted_amount'))['total'] or 0
        expenses_total = Expense.objects.filter(project_id=project.id, approval_status=Expense.ApprovalStatus.ACCEPTED).aggregate(total=Sum('amount'))['total'] or 0
        approved_total = project.approved_budget_total or budgeted
        return response.Response({
            'budgeted_total': budgeted,
            'actual_total': expenses_total,
            'variance': budgeted - expenses_total,
            'remaining_balance': approved_total - expenses_total,
            'approval_status': project.budget_approval_status,
            'rejection_comment': project.budget_rejection_comment,
            'submitted_at': project.budget_submitted_at,
            'approved_at': project.budget_approved_at,
        })
