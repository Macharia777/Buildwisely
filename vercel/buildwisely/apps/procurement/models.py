import uuid
from decimal import Decimal
from django.db import models


class Material(models.Model):
    STATUS_PENDING   = 'PENDING'
    STATUS_ORDERED   = 'ORDERED'
    STATUS_DELIVERED = 'DELIVERED'
    STATUS_CHOICES   = [
        (STATUS_PENDING,   'Pending'),
        (STATUS_ORDERED,   'Ordered'),
        (STATUS_DELIVERED, 'Delivered'),
    ]

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project          = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='materials')
    name             = models.CharField(max_length=200)
    unit             = models.CharField(max_length=50)
    required_by_date = models.DateField(null=True, blank=True)
    status           = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    supplier         = models.CharField(max_length=200, blank=True, default='')
    planned_unit_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notes            = models.TextField(blank=True, default='')
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['required_by_date', 'name']

    def __str__(self):
        return f"{self.name} ({self.project})"

    @property
    def total_required_quantity(self):
        result = self.allocations.aggregate(total=models.Sum('allocated_quantity'))
        return result['total'] or Decimal('0.00')

    @property
    def balance(self):
        totals = self.movements.aggregate(
            received=models.Sum('quantity', filter=models.Q(movement_type=StockMovement.IN)),
            issued=models.Sum('quantity', filter=models.Q(movement_type=StockMovement.OUT)),
        )
        return (totals['received'] or Decimal('0')) - (totals['issued'] or Decimal('0'))


class MaterialAllocation(models.Model):
    id                 = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    material           = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='allocations')
    boq_item           = models.ForeignKey(
        'budget.BOQItem', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='material_allocations',
    )
    allocated_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    notes              = models.TextField(blank=True, default='')
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        ordering       = ['material', 'boq_item']
        unique_together = [('material', 'boq_item')]

    def __str__(self):
        return f"{self.material.name} → {self.boq_item or 'unallocated'}"


class StockMovement(models.Model):
    IN  = 'IN'
    OUT = 'OUT'
    TYPE_CHOICES = [(IN, 'In'), (OUT, 'Out')]

    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    material      = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField(max_length=3, choices=TYPE_CHOICES)
    quantity      = models.DecimalField(max_digits=12, decimal_places=2)
    movement_date = models.DateField()
    supervisor    = models.CharField(max_length=200, blank=True, default='')
    # Where issued material went, and why it went over that item's allocation.
    boq_item      = models.ForeignKey(
        'budget.BOQItem', on_delete=models.SET_NULL, null=True, blank=True, related_name='material_issues')
    over_reason   = models.TextField(blank=True, default='')
    # Set when a goods received note created this entry. Change the note, not the entry.
    grn_line      = models.OneToOneField(
        'GRNLine', on_delete=models.CASCADE, null=True, blank=True, related_name='movement')
    notes         = models.TextField(blank=True, default='')
    # Reuse existing MediaFile — M2M so one file can appear in multiple contexts
    # Material purchase cost is counted here via stock-IN unit_cost.
    # Do NOT also wire material-related Payment Sheet entries into the works drawdown — that would double-count.
    unit_cost     = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    media_files   = models.ManyToManyField(
        'media_gallery.MediaFile', blank=True, related_name='stock_movements',
    )
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-movement_date', '-created_at']

    def __str__(self):
        return f"{self.movement_type} {self.quantity} {self.material.unit} of {self.material.name}"

    def delete(self, *args, **kwargs):
        # Delete MediaFiles that are exclusively attached to this movement
        orphan_media = [mf for mf in self.media_files.all() if mf.stock_movements.count() == 1]
        super().delete(*args, **kwargs)
        for mf in orphan_media:
            mf.delete()


class GoodsReceived(models.Model):
    CONDITION_GOOD    = 'GOOD'
    CONDITION_DAMAGED = 'DAMAGED'
    CONDITION_PARTIAL = 'PARTIAL'
    CONDITION_CHOICES = [
        (CONDITION_GOOD,    'Good'),
        (CONDITION_DAMAGED, 'Damaged'),
        (CONDITION_PARTIAL, 'Partial'),
    ]

    id                  = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project             = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='grns')
    date_received       = models.DateField()
    supplier            = models.CharField(max_length=200)
    delivery_note_ref   = models.CharField(max_length=100, blank=True, default='')
    received_by         = models.CharField(max_length=200)
    condition           = models.CharField(max_length=10, choices=CONDITION_CHOICES, default=CONDITION_GOOD)
    notes               = models.TextField(blank=True, default='')
    # False on notes written before goods received updated the stock.
    posts_stock         = models.BooleanField(default=True, editable=False)
    signature_data      = models.TextField(blank=True, default='')  # base64 PNG from SignatureCanvas
    photos              = models.ManyToManyField('media_gallery.MediaFile', blank=True, related_name='grns')
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_received', '-created_at']

    def __str__(self):
        return f"GRN {self.date_received} – {self.supplier}"


class GRNLine(models.Model):
    id       = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grn      = models.ForeignKey(GoodsReceived, on_delete=models.CASCADE, related_name='lines')
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name='grn_lines')
    quantity = models.DecimalField(max_digits=12, decimal_places=2)  # delivered, including rejected
    rejected_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    unit     = models.CharField(max_length=50, blank=True, default='')
    notes    = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    @property
    def accepted_quantity(self):
        return self.quantity - self.rejected_quantity

    def __str__(self):
        return f"{self.quantity} {self.unit or self.material.unit} of {self.material.name}"
