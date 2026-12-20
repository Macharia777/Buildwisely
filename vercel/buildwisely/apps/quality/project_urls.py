from rest_framework.routers import DefaultRouter
from .views import QAChecklistViewSet, QAItemViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/qa-checklists',
    QAChecklistViewSet,
    basename='project-qa-checklists',
)
router.register(
    r'(?P<project_id>[^/.]+)/qa-checklists/(?P<checklist_id>[^/.]+)/items',
    QAItemViewSet,
    basename='project-qa-items',
)

urlpatterns = router.urls
