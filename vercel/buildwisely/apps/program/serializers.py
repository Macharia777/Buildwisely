from rest_framework import serializers
from .models import ProgramTask, TaskDependency


class ProgramTaskSerializer(serializers.ModelSerializer):
    end_date              = serializers.SerializerMethodField(read_only=True)
    phase_name            = serializers.SerializerMethodField(read_only=True)
    effective_duration_days = serializers.SerializerMethodField(read_only=True)
    variation_impacts     = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = ProgramTask
        fields = [
            'id', 'project', 'phase', 'phase_name',
            'name', 'description',
            'start_date', 'duration_days', 'end_date',
            'effective_duration_days', 'variation_impacts',
            'progress_percent', 'status', 'order', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'project', 'end_date', 'phase_name',
            'effective_duration_days', 'variation_impacts',
            'created_at', 'updated_at',
        ]

    def get_end_date(self, obj) -> str:
        return str(obj.end_date)

    def get_phase_name(self, obj) -> str | None:
        return obj.phase.name if obj.phase_id else None

    def get_effective_duration_days(self, obj) -> int:
        return obj.effective_duration_days

    def get_variation_impacts(self, obj) -> list:
        from apps.variations.models import Variation
        vs = Variation.objects.filter(
            affected_task=obj, status='APPROVED'
        ).exclude(time_impact_days=0).values('id', 'number', 'title', 'time_impact_days')
        return [
            {'id': str(v['id']), 'number': v['number'], 'title': v['title'], 'days': v['time_impact_days']}
            for v in vs
        ]

    def validate_progress_percent(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("progress_percent must be between 0 and 100.")
        return value

    def validate_duration_days(self, value):
        if value < 1:
            raise serializers.ValidationError("duration_days must be at least 1.")
        return value


# ── Dependency helpers ────────────────────────────────────────────────────────

def _reachable(source_id, target_id) -> bool:
    """BFS: can target_id be reached from source_id following predecessor→successor edges?"""
    visited: set = set()
    queue = [source_id]
    while queue:
        node = queue.pop()
        if node == target_id:
            return True
        if node in visited:
            continue
        visited.add(node)
        queue.extend(
            TaskDependency.objects.filter(predecessor_id=node)
                          .values_list('successor_id', flat=True)
        )
    return False


class TaskDependencySerializer(serializers.ModelSerializer):
    predecessor_name = serializers.SerializerMethodField(read_only=True)
    successor_name   = serializers.SerializerMethodField(read_only=True)
    successor        = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model  = TaskDependency
        fields = ['id', 'predecessor', 'predecessor_name', 'successor', 'successor_name', 'lag_days']
        read_only_fields = ['id', 'predecessor_name', 'successor', 'successor_name']

    def get_predecessor_name(self, obj) -> str:
        return obj.predecessor.name

    def get_successor_name(self, obj) -> str:
        return obj.successor.name

    def validate(self, attrs):
        pred = attrs['predecessor']
        succ = self.context['successor']

        if pred.id == succ.id:
            raise serializers.ValidationError('A task cannot depend on itself.')

        if TaskDependency.objects.filter(predecessor=pred, successor=succ).exists():
            raise serializers.ValidationError('This dependency already exists.')

        # Adding pred→succ creates a cycle if succ can already reach pred.
        if _reachable(succ.id, pred.id):
            raise serializers.ValidationError(
                'This dependency would create a circular reference.'
            )

        return attrs
