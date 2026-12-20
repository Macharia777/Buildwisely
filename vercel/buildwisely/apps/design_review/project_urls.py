from rest_framework.routers import DefaultRouter
from .views import DesignReviewViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/design-reviews',
    DesignReviewViewSet,
    basename='project-design-reviews',
)

urlpatterns = router.urls
