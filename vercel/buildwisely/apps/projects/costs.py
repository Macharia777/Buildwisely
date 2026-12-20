"""The owner's view of a project: what was approved, built, spent and certified."""
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum

from apps.budget.boq import boq_progress, percent
from apps.budget.models import BudgetItem, Expense
from apps.finance.models import PaymentCertificate, PaymentSheetEntry
from apps.labour.models import WagePayment
from apps.procurement.models import StockMovement
from apps.variations.models import Variation

ZERO = Decimal('0')


def total(queryset, expression='amount'):
    return queryset.aggregate(total=Sum(expression))['total'] or ZERO


def cost_summary(project):
    """Work done is valued at BOQ rates and already includes labour and materials.

    Actual cost is the money spent. The two are compared and never added together.
    """
    boq = boq_progress(project)
    expenses = Expense.objects.filter(project=project)
    line_cost = ExpressionWrapper(
        F('quantity') * F('unit_cost'), output_field=DecimalField(max_digits=16, decimal_places=2))
    actual = {
        'recorded_costs': total(expenses.filter(approval_status=Expense.ApprovalStatus.ACCEPTED)),
        'wages': total(WagePayment.objects.filter(
            project=project, status=WagePayment.PAID, labourer__labour_type='CONSTRUCTION')),
        'materials': total(StockMovement.objects.filter(
            material__project=project, movement_type=StockMovement.IN, unit_cost__isnull=False), line_cost),
        'subcontractors': total(PaymentSheetEntry.objects.filter(
            project=project, status=PaymentSheetEntry.PAID, sub_contractor__isnull=False)),
    }
    actual_cost = sum(actual.values(), ZERO)
    is_approved = project.budget_approval_status == project.BudgetApprovalStatus.APPROVED
    approved = project.approved_budget_total if is_approved else ZERO
    variations = total(Variation.objects.filter(project=project, status='APPROVED'), 'cost_impact')
    budget = approved + variations

    certificates = PaymentCertificate.objects.filter(project=project)

    def latest_net(*statuses):
        # Certificates are cumulative, so the latest one carries the total.
        cert = certificates.filter(status__in=statuses).order_by('-certificate_number').first()
        return (cert.certified_cumulative_net or ZERO) if cert else ZERO

    issued = list(certificates.filter(status__in=['APPROVED', 'PAID']).prefetch_related('payments'))

    milestones = list(
        project.payment_milestones.filter(number__isnull=False).select_related('certificate').order_by('number'))
    reached = [m.number for m in milestones if boq['planned'] and boq['percent'] >= m.target_percent]
    return {
        'budget': {'approved': approved, 'variations': variations, 'total': budget},
        'boq': boq,
        'actual': {**actual, 'total': actual_cost, 'percent_of_budget': percent(actual_cost, budget)},
        # Positive: the work done is worth more than it has cost so far.
        'value_minus_cost': boq['done'] - actual_cost,
        'certified': latest_net('CERTIFIED', 'APPROVED', 'PAID'),
        'paid': sum((c.paid_total() for c in issued), ZERO),
        'milestones': [{
            'id': str(m.pk), 'number': m.number, 'target_percent': m.target_percent,
            'planned_value': boq['planned'] * m.target_percent / 100,
            'reached': m.number in reached,
            'certificate_status': m.certificate.status if hasattr(m, 'certificate') else None,
        } for m in milestones],
        'milestone_reached': max(reached, default=0),
        'waiting_for_client': {
            'budget': project.budget_approval_status == project.BudgetApprovalStatus.SUBMITTED,
            # Before approval, items are decided together with the whole budget.
            'budget_items': project.budget_items.filter(
                status=BudgetItem.Status.PENDING_APPROVAL).count() if is_approved else 0,
            'costs': expenses.filter(approval_status=Expense.ApprovalStatus.PENDING).count(),
            'certificates': certificates.filter(status=PaymentCertificate.STATUS_CERTIFIED).count(),
            'payments': sum(c.left_to_pay() > 0 for c in issued),
        },
    }
