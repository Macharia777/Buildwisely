from rest_framework import viewsets, permissions
from apps.projects.models import Project
from .models import PaymentSheetEntry
from .payment_serializers import PaymentSheetEntrySerializer


class PaymentSheetEntryViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSheetEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PaymentSheetEntry.objects.filter(project_id=self.kwargs['project_id'])

    def perform_create(self, serializer):
        project = Project.objects.get(pk=self.kwargs['project_id'])
        serializer.save(project=project)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
