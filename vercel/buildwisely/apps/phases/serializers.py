"""Phase serializers."""
from rest_framework import serializers
from .models import Phase, PhaseComment, PhaseProgress, PhaseIssue, PaymentMilestone


class PhaseCommentSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model  = PhaseComment
        fields = '__all__'
        read_only_fields = ('id', 'user', 'created_at')

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.email


class PhaseProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model  = PhaseProgress
        fields = '__all__'
        read_only_fields = ('id', 'updated_by')


class PhaseIssueSerializer(serializers.ModelSerializer):
    reporter_name = serializers.SerializerMethodField()

    class Meta:
        model  = PhaseIssue
        fields = '__all__'
        read_only_fields = ('id', 'reported_by', 'created_at', 'updated_at')

    def get_reporter_name(self, obj):
        if obj.reported_by:
            return obj.reported_by.get_full_name() or obj.reported_by.email
        return None


class PaymentMilestoneSerializer(serializers.ModelSerializer):
    certificate_status = serializers.CharField(source='certificate.status', read_only=True, default=None)

    class Meta:
        model  = PaymentMilestone
        fields = '__all__'
        read_only_fields = ('id', 'created_at')


class PhaseSerializer(serializers.ModelSerializer):
    comments      = PhaseCommentSerializer(many=True, read_only=True)
    issues        = PhaseIssueSerializer(many=True, read_only=True)
    comments_count = serializers.SerializerMethodField()
    issues_count   = serializers.SerializerMethodField()

    class Meta:
        model  = Phase
        fields = '__all__'
        read_only_fields = ('id', 'project', 'created_at', 'updated_at', 'client_approved_at')

    def get_comments_count(self, obj):
        return obj.comments.count()

    def get_issues_count(self, obj):
        return obj.issues.filter(status__in=['OPEN', 'IN_PROGRESS']).count()
