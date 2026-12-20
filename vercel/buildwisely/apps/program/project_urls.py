from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ProgramTaskViewSet

router = DefaultRouter()
router.register(
    r'(?P<project_id>[^/.]+)/program-tasks',
    ProgramTaskViewSet,
    basename='project-program-tasks',
)

urlpatterns = [path('', include(router.urls))]
