
"""Authentication serializers."""
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from .models import AccountEvent, CustomUser


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user profiles.

    Users save their own profile through this, so anything that grants access
    (role, status, staff flags, email) must stay read-only.
    """

    class Meta:
        model = CustomUser
        exclude = ['password', 'status_reason', 'groups', 'user_permissions']
        read_only_fields = [
            'email', 'role', 'is_active', 'account_status', 'is_staff',
            'is_superuser', 'is_verified', 'last_login',
        ]


class AdminUserSerializer(serializers.ModelSerializer):
    """Accounts as admins see and edit them."""

    client_project_count = serializers.IntegerField(read_only=True)
    managed_project_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'email', 'first_name', 'last_name', 'phone', 'role', 'avatar',
            'account_status', 'status_reason', 'created_at', 'last_login',
            'client_project_count', 'managed_project_count',
        ]
        read_only_fields = ['avatar', 'account_status', 'status_reason', 'last_login']

    def validate_email(self, value):
        value = value.strip().lower()
        taken = CustomUser.objects.filter(email__iexact=value)
        if self.instance:
            taken = taken.exclude(pk=self.instance.pk)
        if taken.exists():
            raise serializers.ValidationError('Email already exists.')
        return value

    def validate_role(self, role):
        user = self.instance
        if not user or role == user.role:
            return role
        if user == self.context['request'].user:
            raise serializers.ValidationError('You cannot change your own role.')
        if user.client_projects.exists() or user.managed_projects.exists():
            raise serializers.ValidationError(
                'This person is assigned to projects. Reassign those projects before changing the role.')
        return role

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_role(user.role)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        if 'role' in validated_data:
            instance.set_role(validated_data.pop('role'))
        return super().update(instance, validated_data)


class AccountStatusSerializer(serializers.Serializer):
    """An admin's decision on an account."""

    account_status = serializers.ChoiceField(choices=[
        CustomUser.AccountStatus.ACTIVE, CustomUser.AccountStatus.SUSPENDED, CustomUser.AccountStatus.REJECTED,
    ])
    reason = serializers.CharField(required=False, allow_blank=True, default='', max_length=1000)


class AccountEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountEvent
        fields = ['id', 'action', 'actor_email', 'target', 'target_email', 'detail', 'created_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""

    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)
    role = serializers.ChoiceField(choices=[CustomUser.Roles.CLIENT, CustomUser.Roles.MANAGER, CustomUser.Roles.ARCHITECT], default=CustomUser.Roles.CLIENT)

    class Meta:
        model = CustomUser
        fields = ['email', 'password', 'first_name', 'last_name', 'role', 'phone']

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if CustomUser.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Email already exists.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        if settings.REQUIRE_SIGNUP_APPROVAL:
            user.set_account_status(CustomUser.AccountStatus.PENDING)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for login."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs['email']
        user = authenticate(email=email, password=attrs['password'])
        if not user and email != email.lower():
            user = authenticate(email=email.lower(), password=attrs['password'])
        if not user:
            raise serializers.ValidationError(self.failure_message(email, attrs['password']))
        update_last_login(None, user)
        return auth_response(user)

    @staticmethod
    def failure_message(email, password):
        """Explain a blocked account, but only to someone who knows its password."""
        user = CustomUser.objects.filter(email__iexact=email, is_active=False).first()
        if not user or not user.check_password(password):
            return 'Invalid credentials.'
        status = CustomUser.AccountStatus
        message = {
            status.PENDING: 'Your account is waiting for an administrator to approve it.',
            status.REJECTED: 'Your registration was not approved.',
        }.get(user.account_status, 'Your account has been suspended. Contact an administrator.')
        return f'{message} Reason: {user.status_reason}' if user.status_reason else message


def auth_response(user):
    refresh = RefreshToken.for_user(user)
    return {
        'user': UserSerializer(user).data,
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""

    old_password = serializers.CharField()
    new_password = serializers.CharField()

    def validate_new_password(self, value):
        validate_password(value)
        return value
