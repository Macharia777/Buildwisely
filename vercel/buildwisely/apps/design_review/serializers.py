from rest_framework import serializers
from .models import DesignReview


class DesignReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model  = DesignReview
        fields = [
            'id', 'project', 'review_date', 'reviewer_name',
            'findings', 'actions', 'signed_off', 'signed_off_by',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')
