"""Project-scoped phase and payment-milestone URLs."""
from rest_framework.routers import DefaultRouter
from .views import PhaseViewSet, PaymentMilestoneViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/phases', PhaseViewSet, basename='project-phases')
router.register(r'(?P<project_id>[^/.]+)/milestones', PaymentMilestoneViewSet, basename='project-milestones')

urlpatterns = router.urls
