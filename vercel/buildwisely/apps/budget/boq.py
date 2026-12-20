"""Progress measured against the bill of quantities."""
from decimal import Decimal

ZERO = Decimal('0')


def boq_progress(project):
    """Planned value, value of work done and percent, overall and per section.

    Each line counts only up to its planned quantity, so doing more than planned
    on one line cannot hide unfinished work on another. The excess is reported
    separately as over_plan.
    """
    totals = {'planned': ZERO, 'done': ZERO, 'over_plan': ZERO}
    sections = {}
    for item in project.boq_items.all():
        section = sections.setdefault(item.section or 'Other', {'planned': ZERO, 'done': ZERO, 'over_plan': ZERO})
        counted = min(item.actual_quantity, item.estimated_quantity)
        for row in (totals, section):
            row['planned'] += item.estimated_quantity * item.unit_rate
            row['done'] += counted * item.unit_rate
            row['over_plan'] += (item.actual_quantity - counted) * item.unit_rate
    return {
        **totals,
        'percent': percent(totals['done'], totals['planned']),
        'sections': [
            {'name': name, **row, 'percent': percent(row['done'], row['planned'])}
            for name, row in sections.items()
        ],
    }


def percent(part, whole):
    """Rounded down, so 59.996% never counts as reaching a 60% milestone."""
    if not whole:
        return ZERO
    return (part * 100 / whole).quantize(Decimal('0.01'), rounding='ROUND_DOWN')
