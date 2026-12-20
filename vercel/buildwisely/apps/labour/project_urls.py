from rest_framework.routers import DefaultRouter
from .views import LabourerViewSet, SignInRecordViewSet, WagePaymentViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/labourers',
    LabourerViewSet,
    basename='project-labourers',
)
router.register(
    r'(?P<project_id>[^/.]+)/sign-ins',
    SignInRecordViewSet,
    basename='project-sign-ins',
)
router.register(
    r'(?P<project_id>[^/.]+)/wages',
    WagePaymentViewSet,
    basename='project-wages',
)

urlpatterns = router.urls
