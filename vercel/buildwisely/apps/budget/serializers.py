"""Budget serializers."""
from rest_framework import serializers
from .models import BudgetItem, Expense, BOQItem


class BudgetItemSerializer(serializers.ModelSerializer):
    """Serializer for budget items."""

    class Meta:
        model = BudgetItem
        fields = '__all__'
        read_only_fields = (
            'project',
            'status',
            'actual_amount',
            'client_comment',
            'proposed_by',
            'manager_approved_by',
            'manager_approved_at',
            'client_approved_by',
            'client_approved_at',
            'is_locked',
            'locked_at',
        )

    def validate_budgeted_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Enter an amount greater than zero.')
        return value

    def validate(self, attrs):
        instance = self.instance
        editable_fields = {'budgeted_amount', 'category', 'item_name', 'description'}
        if instance and instance.is_locked and any(field in attrs for field in editable_fields):
            raise serializers.ValidationError('Locked budget items cannot be changed.')

        if instance and any(field in attrs for field in editable_fields):
            attrs['manager_approved_by'] = None
            attrs['manager_approved_at'] = None
            attrs['client_approved_by'] = None
            attrs['client_approved_at'] = None
            attrs['status'] = BudgetItem.Status.DRAFT

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            validated_data['proposed_by'] = request.user
        return super().create(validated_data)


class ExpenseSerializer(serializers.ModelSerializer):
    """Serializer for expenses."""

    item_name = serializers.CharField(source='budget_item.item_name', read_only=True, default='')

    class Meta:
        model = Expense
        fields = '__all__'
        read_only_fields = ('project', 'category', 'paid_by', 'approved_by', 'approval_status',
                            'client_comment', 'decided_at')
        extra_kwargs = {'budget_item': {'required': True, 'allow_null': False}}

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Enter an amount greater than zero.')
        return value


class BOQItemSerializer(serializers.ModelSerializer):
    """Serializer for BOQ items."""

    total_estimated_cost = serializers.SerializerMethodField()
    total_actual_cost = serializers.SerializerMethodField()

    def get_total_estimated_cost(self, obj):
        return float(obj.total_estimated_cost)

    def get_total_actual_cost(self, obj):
        return float(obj.total_actual_cost)

    def validate(self, attrs):
        for field in ('estimated_quantity', 'actual_quantity', 'unit_rate'):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: 'Cannot be negative.'})
        return attrs

    class Meta:
        model = BOQItem
        fields = '__all__'
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')
