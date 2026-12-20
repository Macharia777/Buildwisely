"""Project-scoped budget URLs."""
from rest_framework.routers import DefaultRouter
from .views import BudgetItemViewSet, ExpenseViewSet, BOQItemViewSet, ProjectBudgetViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/budget', ProjectBudgetViewSet, basename='project-budget')
router.register(r'(?P<project_id>[^/.]+)/budget/items', BudgetItemViewSet, basename='project-budget-items')
router.register(r'(?P<project_id>[^/.]+)/budget/expenses', ExpenseViewSet, basename='project-budget-expenses')
router.register(r'(?P<project_id>[^/.]+)/boq', BOQItemViewSet, basename='project-boq')

urlpatterns = router.urls
