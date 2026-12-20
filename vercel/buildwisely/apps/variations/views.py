from decimal import Decimal
from django.db.models import Sum
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.projects.models import Project
from .models import Variation
from .serializers import VariationSerializer


class VariationViewSet(viewsets.ModelViewSet):
    serializer_class = VariationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return Variation.objects.filter(
            project_id=self.kwargs['project_id']
        ).select_related('affected_task')

    def perform_create(self, serializer):
        serializer.save(project=self._project())

    def perform_update(self, serializer):
        serializer.save()
        # Variation status/task/days change may affect programme — re-propagate.
        from apps.program.views import propagate_dates  # lazy — avoids circular import
        propagate_dates(self.kwargs['project_id'])

    def perform_destroy(self, instance):
        project_id = self.kwargs['project_id']
        instance.delete()
        # If the deleted variation had schedule impact, re-propagate to revert.
        from apps.program.views import propagate_dates
        propagate_dates(project_id)

    @action(detail=False, methods=['get'], url_path='approved-total')
    def approved_total(self, request, project_id=None):
        result = Variation.objects.filter(
            project_id=project_id,
            status='APPROVED',
        ).aggregate(total=Sum('cost_impact'))
        total = result['total'] or Decimal('0')
        return Response({'approved_variations_total': str(total)})
