
"""Document URLs."""
from rest_framework.routers import DefaultRouter
from .views import DocumentViewSet, DocumentCategoryViewSet

router = DefaultRouter()
router.register(r'documents', DocumentViewSet, basename='documents')
router.register(r'categories', DocumentCategoryViewSet, basename='document-categories')

urlpatterns = router.urls
