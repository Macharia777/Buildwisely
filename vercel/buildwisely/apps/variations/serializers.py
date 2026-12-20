from rest_framework import serializers
from .models import Variation

# APPROVED→SUBMITTED allows un-approval (schedule undo).
# SUBMITTED→{APPROVED,REJECTED} is the normal approval flow.
_ALLOWED_TRANSITIONS = {
    'SUBMITTED': {'APPROVED', 'REJECTED'},
    'APPROVED':  {'SUBMITTED'},
}


class VariationSerializer(serializers.ModelSerializer):
    affected_task_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Variation
        fields = [
            'id', 'project', 'number', 'title', 'description', 'reason',
            'cost_impact', 'time_impact_days', 'status', 'approved_by',
            'date_submitted', 'date_decided',
            'affected_task', 'affected_task_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'affected_task_name', 'created_at', 'updated_at')

    def get_affected_task_name(self, obj) -> str | None:
        return obj.affected_task.name if obj.affected_task_id else None

    def validate(self, attrs):
        instance = self.instance
        new_status = attrs.get('status')

        if instance and new_status and new_status != instance.status:
            allowed = _ALLOWED_TRANSITIONS.get(instance.status, set())
            if new_status not in allowed:
                raise serializers.ValidationError(
                    {'status': f"Cannot transition from '{instance.status}' to '{new_status}'."}
                )

        return attrs
