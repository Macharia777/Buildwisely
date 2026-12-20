
"""Document serializers."""
from rest_framework import serializers
from .models import Document, DocumentCategory


class DocumentCategorySerializer(serializers.ModelSerializer):
    """Serializer for document categories."""

    class Meta:
        model = DocumentCategory
        fields = '__all__'


class DocumentSerializer(serializers.ModelSerializer):
    """Serializer for documents."""

    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Document
        fields = '__all__'
        extra_kwargs = {
            # Changed only through the share action.
            'shared_with_client': {'read_only': True},
            # Set server-side in perform_create — never required from the client.
            'project':     {'read_only': True},
            'uploaded_by': {'read_only': True},
            # Auto-computed from the uploaded file in perform_create.
            'file_type': {'required': False, 'default': ''},
            'file_size': {'required': False, 'default': 0},
        }
