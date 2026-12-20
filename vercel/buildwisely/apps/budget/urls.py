
"""Budget URLs."""
from rest_framework.routers import DefaultRouter
from .views import BudgetItemViewSet, ExpenseViewSet, BOQItemViewSet

router = DefaultRouter()
router.register(r'items', BudgetItemViewSet, basename='budget-items')
router.register(r'expenses', ExpenseViewSet, basename='budget-expenses')
router.register(r'boq', BOQItemViewSet, basename='boq-items')

urlpatterns = router.urls
