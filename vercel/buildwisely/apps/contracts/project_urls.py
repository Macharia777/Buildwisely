from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import ContractViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/contracts', ContractViewSet, basename='project-contracts')

urlpatterns = [path('', include(router.urls))]
