import django_filters
from rest_framework import permissions, viewsets
from apps.projects.models import Project
from .models import CommunicationLog
from .serializers import CommunicationLogSerializer


class CommunicationLogFilter(django_filters.FilterSet):
    # Explicit BooleanFilter so ?is_commitment=true returns ONLY True rows,
    # not all rows — avoids the loose-match pitfall on boolean fields.
    is_commitment      = django_filters.BooleanFilter()
    follow_up_required = django_filters.BooleanFilter()

    class Meta:
        model  = CommunicationLog
        fields = ['direction', 'comm_type', 'is_commitment', 'follow_up_required']


class CommunicationLogViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = CommunicationLogSerializer
    filterset_class    = CommunicationLogFilter

    def get_queryset(self):
        return CommunicationLog.objects.filter(project_id=self.kwargs['project_id'])

    def perform_create(self, serializer):
        project = Project.objects.get(id=self.kwargs['project_id'])
        serializer.save(project=project)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
