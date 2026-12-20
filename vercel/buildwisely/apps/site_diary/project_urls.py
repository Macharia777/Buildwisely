from rest_framework.routers import DefaultRouter
from .views import DailySiteReportViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/site-reports',
    DailySiteReportViewSet,
    basename='project-site-reports',
)

urlpatterns = router.urls
