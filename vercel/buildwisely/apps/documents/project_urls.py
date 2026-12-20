"""Project-scoped document URLs."""
from rest_framework.routers import DefaultRouter
from .views import DocumentViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/documents', DocumentViewSet, basename='project-documents')

urlpatterns = router.urls
