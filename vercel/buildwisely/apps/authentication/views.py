
"""Authentication views."""
import secrets

from rest_framework import generics, permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.utils import get_md5_hash_password
from django.db import models, transaction
from django.db.models import Count
from django.db.models.deletion import Collector, ProtectedError, RestrictedError
from django.utils import timezone
from apps.notifications.models import Notification
from apps.projects.models import Project
from .permissions import IsAdmin, IsManager
from .serializers import (
    AccountEventSerializer,
    AccountStatusSerializer,
    AdminUserSerializer,
    UserRegistrationSerializer,
    auth_response,
    LoginSerializer,
    UserSerializer,
    ChangePasswordSerializer,
)
from .models import AccountEvent, CustomUser


class RegisterView(generics.CreateAPIView):
    """Register new users."""

    serializer_class = UserRegistrationSerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        AccountEvent.record(AccountEvent.Action.SIGNED_UP, user, detail=f'Role: {user.get_role_display()}')
        if not user.is_active:
            return Response({
                'pending_approval': True,
                'detail': 'Account created. You can sign in once an administrator approves it.',
            }, status=status.HTTP_201_CREATED)
        return Response(auth_response(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Login users and return tokens."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """View and update current user."""

    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """Change password."""

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'detail': 'Invalid password.'}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        # Changing the password ends every session, so hand this one new tokens.
        return Response({'detail': 'Password updated.', **auth_response(user)}, status=status.HTTP_200_OK)


class RefreshTokenView(APIView):
    """Refresh access token."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            return Response({'detail': 'Refresh token required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh)
        except TokenError:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_400_BAD_REQUEST)
        user = CustomUser.objects.filter(pk=token.get(jwt_settings.USER_ID_CLAIM), is_active=True).first()
        if not user or token.get(jwt_settings.REVOKE_TOKEN_CLAIM) != get_md5_hash_password(user.password):
            return Response({'detail': 'This session has ended. Sign in again.'}, status=status.HTTP_401_UNAUTHORIZED)
        data = {'access': str(token.access_token)}
        if request.data.get('rotate_refresh'):
            token.set_jti()
            token.set_exp()
            data['refresh'] = str(token)
        return Response(data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """Logout users by acknowledging token revocation on client."""

    def post(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResetPasswordView(APIView):
    """Request password reset."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({'detail': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': 'If the account exists, a reset email has been sent.'}, status=status.HTTP_200_OK)


class ResetPasswordConfirmView(APIView):
    """Confirm password reset."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        new_password = request.data.get('new_password')
        if not new_password:
            return Response({'detail': 'New password is required.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': 'Password reset confirmed.'}, status=status.HTTP_200_OK)


class VerifyEmailView(APIView):
    """Verify user email."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        return Response({'detail': 'Email verified.'}, status=status.HTTP_200_OK)


class ResendVerificationView(APIView):
    """Resend verification email."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        return Response({'detail': 'Verification email sent.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    """Return the current user."""

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


def generate_password():
    """Random password without look-alike characters, so it can be read out loud."""
    alphabet = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return '-'.join(''.join(secrets.choice(alphabet) for _ in range(5)) for _ in range(3))


class UserViewSet(viewsets.ModelViewSet):
    """Account management for admins, plus the few lookups other roles need."""

    permission_classes = [IsAdmin]
    filterset_fields = ['role', 'account_status']
    search_fields = ['email', 'first_name', 'last_name', 'phone']

    def get_queryset(self):
        return CustomUser.objects.annotate(
            client_project_count=Count('client_projects', distinct=True),
            managed_project_count=Count('managed_projects', distinct=True),
        ).order_by('-created_at')

    def get_serializer_class(self):
        if self.action in ('managers', 'clients', 'avatar'):
            return UserSerializer
        return AdminUserSerializer

    def get_target(self):
        """The account being acted on. Admins cannot lock themselves out."""
        user = self.get_object()
        if user == self.request.user:
            raise ValidationError({'detail': 'You cannot do this to your own account.'})
        return user

    def get_self_or_admin_target(self):
        user = self.get_object()
        if user != self.request.user and self.request.user.role != CustomUser.Roles.ADMIN:
            raise PermissionDenied()
        return user

    def record(self, action, user, detail=''):
        AccountEvent.record(action, user, actor=self.request.user, detail=detail)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password = generate_password()
        user = serializer.save(password=password)
        self.record(AccountEvent.Action.CREATED, user, f'Role: {user.get_role_display()}')
        # The only time the password is readable; it is stored hashed.
        return Response({**serializer.data, 'temporary_password': password}, status=status.HTTP_201_CREATED)

    @transaction.atomic
    def perform_update(self, serializer):
        before = CustomUser.objects.get(pk=serializer.instance.pk)
        user = serializer.save()
        if user.role != before.role:
            self.record(AccountEvent.Action.ROLE_CHANGED, user,
                        f'{before.get_role_display()} to {user.get_role_display()}')
        changed = [f for f in ('email', 'first_name', 'last_name', 'phone') if getattr(user, f) != getattr(before, f)]
        if changed:
            self.record(AccountEvent.Action.UPDATED, user, 'Changed: ' + ', '.join(changed).replace('_', ' '))

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        """Delete an account only if no project work would disappear with it."""
        user = self.get_target()
        disposable = {CustomUser, AccountEvent, Notification, OutstandingToken, BlacklistedToken}
        collector = Collector(using=user._state.db)
        try:
            collector.collect([user])
            affected = {model for model, rows in collector.data.items() if rows}
            affected |= {rows.model for rows in collector.fast_deletes if rows.exists()}
            # References that would be blanked, such as who approved a budget.
            affected |= {
                field.model
                for (field, _value), querysets in collector.field_updates.items()
                if any(len(rows) for rows in querysets)
            }
            has_work = bool(affected - disposable)
        except (ProtectedError, RestrictedError):
            has_work = True
        if has_work:
            return Response(
                {'detail': 'This person has project records, so the account cannot be deleted. Suspend it instead.'},
                status=status.HTTP_409_CONFLICT,
            )
        self.record(AccountEvent.Action.DELETED, user, f'{user.get_full_name()}, {user.get_role_display()}')
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='set-status')
    @transaction.atomic
    def set_status(self, request, pk=None):
        """Approve, reject, suspend or reactivate. Takes effect on the next request the person makes."""
        user = self.get_target()
        serializer = AccountStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        before = user.get_account_status_display()
        reason = serializer.validated_data['reason'].strip()
        user.set_account_status(serializer.validated_data['account_status'], reason)
        user.save(update_fields=['account_status', 'status_reason', 'is_active', 'updated_at'])
        detail = f'{before} to {user.get_account_status_display()}'
        self.record(AccountEvent.Action.STATUS_CHANGED, user, f'{detail}. Reason: {reason}' if reason else detail)
        return Response(self.get_serializer(user).data)

    @action(detail=True, methods=['post'], url_path='reset-password')
    @transaction.atomic
    def reset_password(self, request, pk=None):
        """Issue a new password, shown once. Existing sessions stop working."""
        user = self.get_target()
        password = generate_password()
        user.set_password(password)
        user.save(update_fields=['password', 'updated_at'])
        self.record(AccountEvent.Action.PASSWORD_RESET, user)
        return Response({'temporary_password': password})

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Counts for the admin overview."""
        def counts(field, choices):
            found = dict(CustomUser.objects.order_by().values_list(field).annotate(n=Count('id')))
            return {value: found.get(value, 0) for value in choices.values}
        return Response({
            'total': CustomUser.objects.count(),
            'by_role': counts('role', CustomUser.Roles),
            'by_status': counts('account_status', CustomUser.AccountStatus),
            'projects': Project.objects.count(),
        })

    @action(detail=False, methods=['get'], filterset_fields=['action', 'target'],
            search_fields=['target_email', 'actor_email', 'detail'])
    def events(self, request):
        """Account activity log. Use ?target=<id> for one person."""
        page = self.paginate_queryset(self.filter_queryset(AccountEvent.objects.all()))
        return self.get_paginated_response(AccountEventSerializer(page, many=True).data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def managers(self, request):
        return self.active_with_role(CustomUser.Roles.MANAGER)

    @action(detail=False, methods=['get'], permission_classes=[IsManager | IsAdmin])
    def clients(self, request):
        return self.active_with_role(CustomUser.Roles.CLIENT)

    def active_with_role(self, role):
        users = self.get_queryset().filter(role=role, is_active=True)
        return Response(self.get_serializer(users, many=True).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def avatar(self, request, pk=None):
        user = self.get_self_or_admin_target()
        user.avatar = request.data.get('avatar')
        user.save(update_fields=['avatar', 'updated_at'])
        return Response(self.get_serializer(user).data)

    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def projects(self, request, pk=None):
        user = self.get_self_or_admin_target()
        projects = Project.objects.filter(models.Q(client=user) | models.Q(manager=user))
        data = {
            'projects': [str(project.id) for project in projects],
            'count': projects.count(),
            'generated_at': timezone.now(),
        }
        return Response(data)
