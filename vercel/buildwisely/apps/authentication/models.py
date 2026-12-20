
"""Custom user model."""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from .managers import CustomUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """Custom user with email authentication."""

    class Roles(models.TextChoices):
        CLIENT = 'CLIENT', 'Client'
        MANAGER = 'MANAGER', 'Manager'
        ARCHITECT = 'ARCHITECT', 'Architect'
        ADMIN = 'ADMIN', 'Admin'

    class AccountStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending approval'
        ACTIVE = 'ACTIVE', 'Active'
        SUSPENDED = 'SUSPENDED', 'Suspended'
        REJECTED = 'REJECTED', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.CLIENT)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    # is_active is what Django and the JWT layer enforce; account_status says why.
    # Change both together through set_account_status().
    is_active = models.BooleanField(default=True)
    account_status = models.CharField(
        max_length=20, choices=AccountStatus.choices, default=AccountStatus.ACTIVE, db_index=True,
    )
    status_reason = models.TextField(blank=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login = models.DateTimeField(blank=True, null=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    def __str__(self):
        return self.email

    def set_account_status(self, account_status, reason=''):
        self.account_status = account_status
        self.status_reason = reason
        self.is_active = account_status == self.AccountStatus.ACTIVE

    def set_role(self, role):
        """Set the role and the Django privileges that go with it."""
        self.role = role
        self.is_staff = role == self.Roles.ADMIN
        if not self.is_staff:
            self.is_superuser = False

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name


class AccountEvent(models.Model):
    """Audit trail of sign-ups and of what admins do to accounts."""

    class Action(models.TextChoices):
        SIGNED_UP = 'SIGNED_UP', 'Signed up'
        CREATED = 'CREATED', 'Created'
        UPDATED = 'UPDATED', 'Updated'
        ROLE_CHANGED = 'ROLE_CHANGED', 'Role changed'
        STATUS_CHANGED = 'STATUS_CHANGED', 'Status changed'
        PASSWORD_RESET = 'PASSWORD_RESET', 'Password reset'
        DELETED = 'DELETED', 'Deleted'

    actor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='+')
    target = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='account_events')
    # Emails are copied so the trail survives account deletion.
    actor_email = models.EmailField(blank=True)
    target_email = models.EmailField()
    action = models.CharField(max_length=20, choices=Action.choices)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.action} {self.target_email}'

    @classmethod
    def record(cls, action, target, actor=None, detail=''):
        return cls.objects.create(
            action=action, target=target, target_email=target.email,
            actor=actor, actor_email=actor.email if actor else '', detail=detail,
        )
