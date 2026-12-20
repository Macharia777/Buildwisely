from rest_framework.routers import DefaultRouter
from .views import NearMissViewSet, AccidentReportViewSet, PPEIssueViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/near-misses',  NearMissViewSet,       basename='project-near-misses')
router.register(r'(?P<project_id>[^/.]+)/accidents',    AccidentReportViewSet, basename='project-accidents')
router.register(r'(?P<project_id>[^/.]+)/ppe',          PPEIssueViewSet,       basename='project-ppe')

urlpatterns = router.urls
