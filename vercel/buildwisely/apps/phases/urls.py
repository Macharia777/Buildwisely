
"""Phase URLs."""
from rest_framework.routers import DefaultRouter
from .views import PhaseViewSet, PhaseCommentViewSet, PhaseProgressViewSet

router = DefaultRouter()
router.register(r'phases', PhaseViewSet, basename='phases')
router.register(r'comments', PhaseCommentViewSet, basename='phase-comments')
router.register(r'progress', PhaseProgressViewSet, basename='phase-progress')

urlpatterns = router.urls
