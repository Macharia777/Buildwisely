from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import CommunicationLogViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/communications',
    CommunicationLogViewSet,
    basename='project-communications',
)

urlpatterns = [path('', include(router.urls))]
