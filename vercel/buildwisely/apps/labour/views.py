from decimal import Decimal
from django.db.models import Sum, Q
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from apps.projects.models import Project
from .models import Labourer, SignInRecord, WagePayment
from .serializers import LabourerSerializer, SignInRecordSerializer, WagePaymentSerializer


def _check_project_access(user, project):
    role = getattr(user, 'role', '')
    if role == 'MANAGER' and project.manager_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role == 'CLIENT' and project.client_id != user.id:
        raise PermissionDenied('You are not allowed to access this project.')
    if role not in ('MANAGER', 'CLIENT') and not getattr(user, 'is_staff', False):
        raise PermissionDenied('You are not allowed to access this project.')


class LabourerViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = LabourerSerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        return Labourer.objects.filter(project_id=self._project().id)

    def perform_create(self, serializer):
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class SignInRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = SignInRecordSerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        qs   = SignInRecord.objects.filter(project_id=self._project().id).select_related('labourer')
        date = self.request.query_params.get('date')
        if date:
            qs = qs.filter(date=date)
        return qs

    def perform_create(self, serializer):
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class WagePaymentViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = WagePaymentSerializer

    def _project(self):
        project = Project.objects.get(id=self.kwargs['project_id'])
        _check_project_access(self.request.user, project)
        return project

    def get_queryset(self):
        return WagePayment.objects.filter(project_id=self._project().id).select_related('labourer')

    def perform_create(self, serializer):
        serializer.save(project_id=self._project().id)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()

    @action(detail=False, methods=['get'], url_path='totals')
    def totals(self, request, project_id=None):
        project = self._project()
        agg = WagePayment.objects.filter(project=project).aggregate(
            construction_paid=Sum(
                'amount', filter=Q(labourer__labour_type='CONSTRUCTION', status='PAID')),
            construction_pending=Sum(
                'amount', filter=Q(labourer__labour_type='CONSTRUCTION', status='PENDING')),
            operational_paid=Sum(
                'amount', filter=Q(labourer__labour_type='OPERATIONAL', status='PAID')),
            operational_pending=Sum(
                'amount', filter=Q(labourer__labour_type='OPERATIONAL', status='PENDING')),
        )
        return Response({k: str(v or Decimal('0')) for k, v in agg.items()})
