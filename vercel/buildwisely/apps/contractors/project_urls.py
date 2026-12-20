from rest_framework.routers import DefaultRouter
from .views import SubContractorViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/subcontractors',
    SubContractorViewSet,
    basename='project-subcontractors',
)

urlpatterns = router.urls
