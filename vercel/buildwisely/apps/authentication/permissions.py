
"""Authentication permissions."""
from rest_framework import permissions


class IsClient(permissions.BasePermission):
    """Allow only client users."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'CLIENT'


class IsManager(permissions.BasePermission):
    """Allow only manager users."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'MANAGER'


class IsAdmin(permissions.BasePermission):
    """Allow only admin users."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'ADMIN'


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Object-level permission for owners."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return getattr(obj, 'uploaded_by', None) == request.user
