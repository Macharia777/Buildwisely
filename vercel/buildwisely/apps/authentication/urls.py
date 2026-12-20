
"""Authentication URLs."""
from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    UserProfileView,
    ChangePasswordView,
    RefreshTokenView,
    LogoutView,
    ResetPasswordView,
    ResetPasswordConfirmView,
    VerifyEmailView,
    ResendVerificationView,
    MeView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', RefreshTokenView.as_view(), name='token-refresh'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('me/', MeView.as_view(), name='me'),
    path('reset-password/', ResetPasswordView.as_view(), name='reset-password'),
    path('reset-password-confirm/', ResetPasswordConfirmView.as_view(), name='reset-password-confirm'),
    path('verify-email/', VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend-verification'),
    path('password/change/', ChangePasswordView.as_view(), name='password-change'),
]
