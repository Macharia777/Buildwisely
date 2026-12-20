from decimal import Decimal
from rest_framework import serializers
from .models import Material, MaterialAllocation, StockMovement, GoodsReceived, GRNLine


class StockMovementSerializer(serializers.ModelSerializer):
    media_file_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    media_files_detail = serializers.SerializerMethodField()
    line_cost          = serializers.SerializerMethodField(read_only=True)
    boq_item_description = serializers.CharField(source='boq_item.item_description', read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = [
            'id', 'material', 'movement_type', 'quantity', 'unit_cost', 'line_cost',
            'boq_item', 'boq_item_description', 'over_reason', 'grn_line',
            'movement_date', 'supervisor', 'notes', 'media_file_ids', 'media_files_detail',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'material', 'line_cost', 'grn_line', 'created_at', 'updated_at')

    def get_line_cost(self, obj):
        if obj.movement_type == 'IN' and obj.unit_cost is not None:
            return str((Decimal(str(obj.quantity)) * Decimal(str(obj.unit_cost))).quantize(Decimal('0.01')))
        return None

    def get_media_files_detail(self, obj):
        return [
            {'id': str(mf.id), 'file_type': mf.file_type, 'file': mf.file.url if mf.file else None,
             'thumbnail': mf.thumbnail.url if mf.thumbnail else None, 'caption': mf.caption}
            for mf in obj.media_files.all()
        ]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def create(self, validated_data):
        media_ids = validated_data.pop('media_file_ids', [])
        movement = super().create(validated_data)
        if media_ids:
            from apps.media_gallery.models import MediaFile
            movement.media_files.set(MediaFile.objects.filter(id__in=media_ids))
        return movement

    def update(self, instance, validated_data):
        media_ids = validated_data.pop('media_file_ids', None)
        movement = super().update(instance, validated_data)
        if media_ids is not None:
            from apps.media_gallery.models import MediaFile
            movement.media_files.set(MediaFile.objects.filter(id__in=media_ids))
        return movement


class MaterialAllocationSerializer(serializers.ModelSerializer):
    boq_item_description = serializers.SerializerMethodField()
    is_orphan = serializers.SerializerMethodField()

    class Meta:
        model = MaterialAllocation
        fields = [
            'id', 'material', 'boq_item', 'boq_item_description',
            'is_orphan', 'allocated_quantity', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'material', 'created_at', 'updated_at')

    def get_boq_item_description(self, obj):
        return obj.boq_item.item_description if obj.boq_item else None

    def get_is_orphan(self, obj):
        return obj.boq_item_id is None

    def validate(self, attrs):
        material_id = self.context.get('material_id')
        boq_item = attrs.get('boq_item')
        if material_id and boq_item:
            qs = MaterialAllocation.objects.filter(material_id=material_id, boq_item=boq_item)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'boq_item': 'An allocation for this BOQ item already exists on this material.'}
                )
        return attrs


class MaterialSerializer(serializers.ModelSerializer):
    allocations = MaterialAllocationSerializer(many=True, read_only=True)
    movements   = StockMovementSerializer(many=True, read_only=True)
    total_required_quantity = serializers.SerializerMethodField()
    balance      = serializers.SerializerMethodField()
    supply_status = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = [
            'id', 'project', 'name', 'unit', 'required_by_date',
            'status', 'supplier', 'planned_unit_cost', 'notes',
            'created_at', 'updated_at',
            'total_required_quantity', 'balance', 'supply_status',
            'allocations', 'movements',
        ]
        read_only_fields = ('id', 'project', 'created_at', 'updated_at')

    def get_total_required_quantity(self, obj):
        return float(obj.total_required_quantity)

    def get_balance(self, obj):
        return float(obj.balance)

    def get_supply_status(self, obj):
        balance  = self.get_balance(obj)
        required = float(obj.total_required_quantity)
        if balance < 0:
            return 'NEGATIVE'
        if balance == 0:
            return 'NONE'
        if required == 0 or balance >= required:
            return 'COVERED'
        return 'SHORT'


class GRNLineSerializer(serializers.ModelSerializer):
    material_name = serializers.SerializerMethodField()
    material_unit = serializers.SerializerMethodField()

    class Meta:
        model = GRNLine
        fields = [
            'id', 'material', 'material_name', 'material_unit',
            'quantity', 'rejected_quantity', 'unit_cost', 'unit', 'notes', 'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_material_name(self, obj):
        return obj.material.name

    def get_material_unit(self, obj):
        return obj.material.unit

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value


    def validate(self, attrs):
        rejected = attrs.get('rejected_quantity', 0)
        if rejected < 0 or rejected > attrs['quantity']:
            raise serializers.ValidationError({'rejected_quantity': 'Must be between zero and the quantity delivered.'})
        if attrs.get('unit_cost') is not None and attrs['unit_cost'] < 0:
            raise serializers.ValidationError({'unit_cost': 'Cannot be negative.'})
        return attrs


class GoodsReceivedSerializer(serializers.ModelSerializer):
    lines      = GRNLineSerializer(many=True, read_only=True)
    lines_data = GRNLineSerializer(many=True, write_only=True, required=False)
    photo_ids    = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False, default=list,
    )
    photos_detail = serializers.SerializerMethodField()

    class Meta:
        model = GoodsReceived
        fields = [
            'id', 'project', 'date_received', 'supplier', 'delivery_note_ref',
            'received_by', 'condition', 'notes', 'signature_data', 'posts_stock',
            'lines', 'lines_data', 'photo_ids', 'photos_detail',
            'created_at', 'updated_at',
        ]
        read_only_fields = ('id', 'project', 'posts_stock', 'created_at', 'updated_at')

    def validate_lines_data(self, lines):
        project_id = str(self.context['view'].kwargs['project_id'])
        if any(str(line['material'].project_id) != project_id for line in lines):
            raise serializers.ValidationError('Select materials from this project.')
        return lines

    def get_photos_detail(self, obj):
        return [
            {
                'id': str(mf.id),
                'file': mf.file.url if mf.file else None,
                'thumbnail': mf.thumbnail.url if mf.thumbnail else None,
                'file_type': mf.file_type,
            }
            for mf in obj.photos.all()
        ]

    def _save_lines(self, grn, lines_data):
        grn.lines.all().delete()
        for item in lines_data:
            GRNLine.objects.create(grn=grn, **item)

    def create(self, validated_data):
        lines_data = validated_data.pop('lines_data', [])
        photo_ids  = validated_data.pop('photo_ids', [])
        grn = super().create(validated_data)
        self._save_lines(grn, lines_data)
        if photo_ids:
            from apps.media_gallery.models import MediaFile
            grn.photos.set(MediaFile.objects.filter(id__in=photo_ids))
        return grn

    def update(self, instance, validated_data):
        lines_data = validated_data.pop('lines_data', None)
        photo_ids  = validated_data.pop('photo_ids', None)
        grn = super().update(instance, validated_data)
        if lines_data is not None:
            self._save_lines(grn, lines_data)
        if photo_ids is not None:
            from apps.media_gallery.models import MediaFile
            grn.photos.set(MediaFile.objects.filter(id__in=photo_ids))
        return grn
