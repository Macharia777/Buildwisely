from django.db import transaction
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from apps.projects.models import Project
from . import cost_review
from .models import CostReview


class IsClient(permissions.BasePermission):
    """Findings can be about the manager, so only the client reads them."""

    message = 'Only the client can see the cost checks.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'CLIENT'


class CostReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = CostReview
        fields = ('id', 'summary', 'findings', 'failed', 'created_at')


class CostReviewViewSet(viewsets.GenericViewSet):
    serializer_class = CostReviewSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        return CostReview.objects.filter(project_id=self.kwargs['project_id'])

    def _reply(self, **extra):
        latest = self.get_queryset().first()
        return Response({
            'ai': cost_review.ai_is_set_up(), 'latest': latest and self.get_serializer(latest).data, **extra,
        })

    def list(self, request, project_id=None):
        return self._reply()

    def create(self, request, project_id=None):
        project = Project.objects.select_related('client', 'manager').get(pk=project_id)
        if not (project.boq_items.exists() or project.materials.exists() or project.expenses.exists()):
            raise ValidationError({'detail': 'There are no figures to check yet. Add the BOQ, materials or costs first.'})
        findings = cost_review.find(project)
        latest = self.get_queryset().first()
        figures_hash = cost_review.fingerprint(findings)
        if latest and latest.figures_hash == figures_hash and not latest.failed:
            return self._reply(unchanged=True)

        decided = {f['id']: f['decision'] for f in latest.findings} if latest else {}
        for finding in findings:
            finding['decision'] = decided.get(finding['id'], '')
        # Saved before the AI is asked, so the findings are there even if it never answers.
        saved = CostReview.objects.create(
            project=project, requested_by=request.user, figures_hash=figures_hash, findings=findings)
        if findings and cost_review.ai_is_set_up():
            try:
                saved.summary, response = cost_review.write_note(project, findings)
                saved.model = response.get('model') or ''
                saved.input_tokens = response.get('prompt_eval_count') or 0
                saved.output_tokens = response.get('eval_count') or 0
            except cost_review.AiFailed:
                saved.failed = True
            # Not `findings`: the client may have marked one while the AI was writing.
            saved.save(update_fields=['summary', 'model', 'input_tokens', 'output_tokens', 'failed'])
        return self._reply()

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def mark(self, request, project_id=None, pk=None):
        """The client says a finding is fine, or that they are following it up."""
        saved = get_object_or_404(self.get_queryset().select_for_update(), pk=pk)
        decision = request.data.get('decision')
        finding = next((f for f in saved.findings if f['id'] == request.data.get('finding')), None)
        if not finding or decision not in ('', 'FINE', 'FOLLOW_UP'):
            raise ValidationError({'detail': 'Choose a finding and a decision.'})
        finding['decision'] = decision
        saved.save(update_fields=['findings'])
        return self._reply()
