from rest_framework.routers import DefaultRouter
from .views import OverheadEntryViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/overheads',
    OverheadEntryViewSet,
    basename='project-overheads',
)

urlpatterns = router.urls
