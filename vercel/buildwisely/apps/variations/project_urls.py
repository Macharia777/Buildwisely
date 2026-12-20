from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import VariationViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/variations', VariationViewSet, basename='project-variations')

urlpatterns = [path('', include(router.urls))]
