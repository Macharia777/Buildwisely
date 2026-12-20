from decimal import Decimal
from django.db.models import ExpressionWrapper, F, Sum
from django.db.models import DecimalField as DjDecimalField
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.projects.models import Project
from core.utils import plain_numbers
from .stock import check_issue, post_grn, reconcile, stock_change
from .models import Material, MaterialAllocation, StockMovement, GoodsReceived
from .serializers import (
    MaterialSerializer, MaterialAllocationSerializer, StockMovementSerializer,
    GoodsReceivedSerializer,
)


class MaterialViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return (
            Material.objects
            .filter(project_id=self.kwargs['project_id'])
            .prefetch_related('allocations__boq_item', 'movements__media_files')
        )

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        if instance.movements.exists() or instance.grn_lines.exists():
            raise ValidationError({'detail': 'This material has stock records, so it cannot be deleted.'})
        instance.delete()

    @action(detail=False, methods=['get'])
    def reconciliation(self, request, project_id=None):
        return Response(plain_numbers(reconcile(self._project())))

    @action(detail=False, methods=['get'], url_path='purchase-total')
    def purchase_total(self, request, project_id=None):
        # Material purchase cost is counted here via stock-IN unit_cost.
        # Do NOT also wire material-related Payment Sheet entries into the works drawdown — that would double-count.
        result = StockMovement.objects.filter(
            material__project_id=project_id,
            movement_type=StockMovement.IN,
            unit_cost__isnull=False,
        ).aggregate(
            total=Sum(
                ExpressionWrapper(
                    F('quantity') * F('unit_cost'),
                    output_field=DjDecimalField(max_digits=14, decimal_places=2),
                )
            )
        )
        return Response({'material_purchase_total': str(result['total'] or Decimal('0'))})


class MaterialAllocationViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialAllocationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['material_id'] = self.kwargs.get('material_id')
        return ctx

    def get_queryset(self):
        return MaterialAllocation.objects.filter(
            material_id=self.kwargs['material_id'],
            material__project_id=self.kwargs['project_id'],
        ).select_related('boq_item')

    def perform_create(self, serializer):
        material = Material.objects.get(
            pk=self.kwargs['material_id'],
            project_id=self.kwargs['project_id'],
        )
        serializer.save(material=material)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()


class StockMovementViewSet(viewsets.ModelViewSet):
    serializer_class = StockMovementSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return StockMovement.objects.filter(
            material_id=self.kwargs['material_id'],
            material__project_id=self.kwargs['project_id'],
        ).prefetch_related('media_files')

    def _material(self):
        return Material.objects.select_related('project').get(
            pk=self.kwargs['material_id'],
            project_id=self.kwargs['project_id'],
        )

    def _require_own_entry(self, movement):
        if movement.grn_line_id:
            raise ValidationError({'detail': 'This entry came from a goods received note. Change the note instead.'})

    def perform_create(self, serializer):
        material = self._material()
        with stock_change(material.project):
            check_issue(serializer.save(material=material))

    def perform_update(self, serializer):
        self._require_own_entry(serializer.instance)
        with stock_change(self._material().project):
            check_issue(serializer.save())

    def perform_destroy(self, instance):
        self._require_own_entry(instance)
        with stock_change(self._material().project):
            instance.delete()


class GoodsReceivedViewSet(viewsets.ModelViewSet):
    serializer_class   = GoodsReceivedSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class   = None

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return (
            GoodsReceived.objects
            .filter(project_id=self.kwargs['project_id'])
            .prefetch_related('lines__material', 'photos')
        )

    def perform_create(self, serializer):
        project = self._project()
        with stock_change(project):
            post_grn(serializer.save(project=project))

    def perform_update(self, serializer):
        with stock_change(self._project()):
            # The note was loaded with its old lines, so read it again.
            post_grn(GoodsReceived.objects.get(pk=serializer.save().pk))

    def perform_destroy(self, instance):
        with stock_change(self._project()):
            instance.delete()
