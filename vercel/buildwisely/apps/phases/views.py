"""Phase viewsets — extended with approval, notes, issues, payment milestones."""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, decorators, response, serializers, status, permissions
from rest_framework.exceptions import ValidationError
from .models import Phase, PhaseComment, PhaseProgress, PhaseIssue, PaymentMilestone
from .serializers import (
    PhaseSerializer, PhaseCommentSerializer, PhaseProgressSerializer,
    PhaseIssueSerializer, PaymentMilestoneSerializer,
)


class PhaseViewSet(viewsets.ModelViewSet):
    serializer_class   = PhaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Phase.objects.select_related("project").prefetch_related("comments", "issues")
        project_id = self.kwargs.get("project_id")
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs.order_by("order")

    def perform_create(self, serializer):
        project_id = self.kwargs.get("project_id")
        if project_id:
            serializer.save(project_id=project_id)
        else:
            serializer.save()

    @decorators.action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request, pk=None, project_id=None):
        phase = self.get_object()
        status_val = request.data.get("status")
        valid = [c[0] for c in Phase.Status.choices]
        if status_val not in valid:
            return response.Response({"detail": f"status must be one of {valid}"}, status=status.HTTP_400_BAD_REQUEST)
        phase.status = status_val
        if status_val == "COMPLETED" and not phase.actual_completion:
            phase.actual_completion = timezone.now().date()
            phase.progress_percentage = 100
        phase.save()
        return response.Response(PhaseSerializer(phase).data)

    @decorators.action(detail=True, methods=["patch"], url_path="progress")
    def update_progress(self, request, pk=None, project_id=None):
        phase = self.get_object()
        val = int(request.data.get("progress_percentage", request.data.get("progress", 0)))
        phase.progress_percentage = min(100, max(0, val))
        phase.save(update_fields=["progress_percentage", "updated_at"])
        return response.Response(PhaseSerializer(phase).data)

    @decorators.action(detail=True, methods=["patch"], url_path="notes")
    def update_notes(self, request, pk=None, project_id=None):
        phase = self.get_object()
        phase.manager_notes = request.data.get("manager_notes", phase.manager_notes)
        phase.delay_reason  = request.data.get("delay_reason", phase.delay_reason)
        phase.save(update_fields=["manager_notes", "delay_reason", "updated_at"])
        return response.Response(PhaseSerializer(phase).data)

    @decorators.action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None, project_id=None):
        phase    = self.get_object()
        approval = request.data.get("approval")
        note     = request.data.get("note", "")
        valid    = [c[0] for c in Phase.ClientApproval.choices]
        if approval not in valid:
            return response.Response({"detail": f"approval must be one of {valid}"}, status=status.HTTP_400_BAD_REQUEST)
        phase.client_approval      = approval
        phase.client_approval_note = note
        phase.client_approved_at   = timezone.now()
        if approval == "CHANGES_REQUESTED":
            phase.status = Phase.Status.ON_HOLD
        phase.save()
        return response.Response(PhaseSerializer(phase).data)

    @decorators.action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request, pk=None, project_id=None):
        phase = self.get_object()
        if request.method == "GET":
            return response.Response(PhaseCommentSerializer(phase.comments.all(), many=True).data)
        s = PhaseCommentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save(phase=phase, user=request.user)
        return response.Response(s.data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=True, methods=["get", "post"], url_path="issues")
    def issues(self, request, pk=None, project_id=None):
        phase = self.get_object()
        if request.method == "GET":
            return response.Response(PhaseIssueSerializer(phase.issues.all(), many=True).data)
        s = PhaseIssueSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save(phase=phase, reported_by=request.user)
        return response.Response(s.data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=True, methods=["get"], url_path="workers")
    def workers(self, request, pk=None, project_id=None):
        phase = self.get_object()
        return response.Response([
            {"id": str(u.id), "name": u.get_full_name(), "email": u.email}
            for u in phase.assigned_workers.all()
        ])

    @decorators.action(detail=True, methods=["post"], url_path="workers/assign")
    def assign_workers(self, request, pk=None, project_id=None):
        phase = self.get_object()
        phase.assigned_workers.set(request.data.get("user_ids", []))
        return response.Response({"detail": "Workers assigned."})

    @decorators.action(detail=True, methods=["get"], url_path="media")
    def media(self, request, pk=None, project_id=None):
        return response.Response({"media_file_ids": []})


class PaymentMilestoneViewSet(viewsets.ReadOnlyModelViewSet):
    """The certificate milestones. Their progress comes from the BOQ, so only the targets can be set."""

    serializer_class   = PaymentMilestoneSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PaymentMilestone.objects.filter(project_id=self.kwargs["project_id"]).select_related("certificate")

    @decorators.action(detail=False, methods=["put"])
    @transaction.atomic
    def targets(self, request, project_id=None):
        """Body: {"targets": [20, 40, 60, 80, 100]}"""
        milestones = list(self.get_queryset().filter(number__isnull=False).order_by("number"))
        if any(getattr(m, "certificate", None) and m.certificate.status != "DRAFT" for m in milestones):
            raise ValidationError({"detail": "Targets are locked because a certificate was submitted."})
        field = serializers.ListField(
            child=serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0.01"), max_value=100),
            min_length=len(milestones), max_length=len(milestones),
        )
        targets = field.run_validation(request.data.get("targets"))
        if targets != sorted(set(targets)) or targets[-1] != 100:
            raise ValidationError({"detail": "Each target must be higher than the one before, and the last must be 100%."})
        for milestone, target in zip(milestones, targets):
            milestone.target_percent = target
            milestone.save(update_fields=["target_percent"])
        return self.list(request)


class PhaseCommentViewSet(viewsets.ModelViewSet):
    queryset           = PhaseComment.objects.all().select_related("phase", "user")
    serializer_class   = PhaseCommentSerializer
    permission_classes = [permissions.IsAuthenticated]


class PhaseProgressViewSet(viewsets.ModelViewSet):
    queryset           = PhaseProgress.objects.all().select_related("phase", "updated_by")
    serializer_class   = PhaseProgressSerializer
    permission_classes = [permissions.IsAuthenticated]
