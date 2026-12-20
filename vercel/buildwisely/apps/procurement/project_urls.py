from rest_framework.routers import DefaultRouter
from .views import MaterialViewSet, MaterialAllocationViewSet, StockMovementViewSet, GoodsReceivedViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/materials',
    MaterialViewSet,
    basename='project-materials',
)
router.register(
    r'(?P<project_id>[^/.]+)/materials/(?P<material_id>[^/.]+)/allocations',
    MaterialAllocationViewSet,
    basename='project-material-allocations',
)
router.register(
    r'(?P<project_id>[^/.]+)/materials/(?P<material_id>[^/.]+)/movements',
    StockMovementViewSet,
    basename='project-material-movements',
)

router.register(
    r'(?P<project_id>[^/.]+)/grns',
    GoodsReceivedViewSet,
    basename='project-grns',
)

urlpatterns = router.urls
