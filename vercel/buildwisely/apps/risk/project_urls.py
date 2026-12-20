from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import RiskViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/risks', RiskViewSet, basename='project-risks')

urlpatterns = [path('', include(router.urls))]
