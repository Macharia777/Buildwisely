from rest_framework.routers import DefaultRouter
from .views import PaymentCertificateViewSet
from .cost_review_views import CostReviewViewSet
from .payment_views import PaymentSheetEntryViewSet

router = DefaultRouter()
router.register(r'(?P<project_id>[^/.]+)/certificates', PaymentCertificateViewSet, basename='project-certificates')
router.register(r'(?P<project_id>[^/.]+)/payments', PaymentSheetEntryViewSet, basename='project-payments')
router.register(r'(?P<project_id>[^/.]+)/cost-reviews', CostReviewViewSet, basename='project-cost-reviews')

urlpatterns = router.urls
