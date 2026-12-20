
"""Media gallery URLs."""
from rest_framework.routers import DefaultRouter
from .views import MediaFileViewSet, MediaFolderViewSet, ShareLinkViewSet, MediaAccessLogViewSet

router = DefaultRouter()
router.register(r'files', MediaFileViewSet, basename='media-files')
router.register(r'folders', MediaFolderViewSet, basename='media-folders')
router.register(r'share-links', ShareLinkViewSet, basename='media-share-links')
router.register(r'access-logs', MediaAccessLogViewSet, basename='media-access-logs')

urlpatterns = router.urls
