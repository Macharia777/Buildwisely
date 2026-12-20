"""Project-scoped media URLs."""
from rest_framework.routers import DefaultRouter
from .views import MediaFileViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/media', MediaFileViewSet, basename='project-media')

urlpatterns = router.urls
