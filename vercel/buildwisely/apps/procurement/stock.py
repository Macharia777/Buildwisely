"""Stock rules: the store never goes below zero, and issues are checked against the BOQ."""
from contextlib import contextmanager
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q, Sum
from rest_framework.exceptions import ValidationError

from .models import GRNLine, Material, StockMovement

ZERO = Decimal('0')
IN = Q(movement_type=StockMovement.IN)
OUT = Q(movement_type=StockMovement.OUT)


@contextmanager
def stock_change(project):
    """Run a change to stock, and undo it if any material would fall below zero."""
    with transaction.atomic():
        before = {m.pk: m.balance for m in Material.objects.select_for_update().filter(project=project)}
        yield
        for material in Material.objects.filter(project=project):
            balance = material.balance
            # Old records may already be negative. Only refuse making it worse.
            if balance < 0 and balance < before.get(material.pk, ZERO):
                raise ValidationError({
                    'detail': f'Not enough {material.name} in store. This would leave {balance:f} {material.unit}.'})


def check_issue(movement):
    """Issued material must name its BOQ item. Going over the allocation needs a reason."""
    if movement.movement_type != StockMovement.OUT:
        return
    if not movement.boq_item_id:
        raise ValidationError({'detail': 'Choose the BOQ item this material is for.'})
    material = movement.material
    allocated = material.allocations.filter(boq_item=movement.boq_item).aggregate(
        total=Sum('allocated_quantity'))['total'] or ZERO
    issued = material.movements.filter(OUT, boq_item=movement.boq_item).aggregate(total=Sum('quantity'))['total'] or ZERO
    if issued > allocated:
        if not movement.over_reason.strip():
            raise ValidationError({'detail': (
                f'This takes the item to {issued:f} {material.unit}, over its allocation of '
                f'{allocated:f}. Give a reason to continue.'), 'code': 'over_allocation'})
    elif movement.over_reason:
        movement.over_reason = ''
        movement.save(update_fields=['over_reason'])


def post_grn(grn):
    """Put the accepted goods of a note into stock. Deleting a line removes its entry."""
    if not grn.posts_stock:
        return
    for line in grn.lines.all():
        if line.accepted_quantity <= 0:
            continue
        StockMovement.objects.update_or_create(grn_line=line, defaults={
            'material': line.material, 'movement_type': StockMovement.IN, 'quantity': line.accepted_quantity,
            'unit_cost': line.unit_cost, 'movement_date': grn.date_received, 'supervisor': grn.received_by,
            'notes': f'Goods received from {grn.supplier}' + (
                f' (note {grn.delivery_note_ref})' if grn.delivery_note_ref else ''),
        })


def reconcile(project):
    """Required, received, issued and in store for each material, with warnings."""
    rejected = dict(GRNLine.objects.filter(grn__project=project).order_by().values_list('material').annotate(Sum('rejected_quantity')))
    rows = []
    for material in Material.objects.filter(project=project).prefetch_related('allocations__boq_item'):
        stock = material.movements.aggregate(
            received=Sum('quantity', filter=IN), issued=Sum('quantity', filter=OUT),
            priced=Sum('quantity', filter=IN & Q(unit_cost__isnull=False)),
            paid=Sum(F('quantity') * F('unit_cost'), filter=IN & Q(unit_cost__isnull=False)),
        )
        stock = {key: value or ZERO for key, value in stock.items()}
        required = expected = ZERO
        for allocation in material.allocations.all():
            required += allocation.allocated_quantity
            item = allocation.boq_item
            if item and item.estimated_quantity:
                expected += allocation.allocated_quantity * min(item.actual_quantity / item.estimated_quantity, 1)
        planned_price = material.planned_unit_cost
        price_difference = stock['paid'] - stock['priced'] * planned_price if planned_price is not None else None
        over_issues = material.movements.filter(OUT).exclude(over_reason='').count()
        flags = []
        if required and stock['received'] > required:
            flags.append('OVER_BOUGHT')
        if over_issues or (required and stock['issued'] > required):
            flags.append('OVER_USED')
        # Some material is always issued just before the work is measured.
        if stock['issued'] > expected + required / 10:
            flags.append('USE_AHEAD_OF_WORK')
        if price_difference and price_difference > 0:
            flags.append('PRICE_ABOVE_PLAN')
        if stock['received'] < stock['issued']:
            flags.append('NEGATIVE_STOCK')
        rows.append({
            'id': str(material.pk), 'name': material.name, 'unit': material.unit,
            'required': required, 'received': stock['received'], 'rejected': rejected.get(material.pk) or ZERO,
            'issued': stock['issued'], 'in_store': stock['received'] - stock['issued'],
            'expected_use': round(expected, 2), 'planned_unit_cost': planned_price,
            'average_unit_cost': round(stock['paid'] / stock['priced'], 2) if stock['priced'] else None,
            'price_difference': None if price_difference is None else round(price_difference, 2),
            'over_issues': over_issues, 'flags': flags,
        })
    return rows
