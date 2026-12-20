# core/permissions.py
from rest_framework.permissions import BasePermission

from .models import Profile


class IsAdminRole(BasePermission):
    """A logged-in account whose profile role is Admin (or a Django superuser)."""
    message = 'Only an admin can do this. Log in with an admin account.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser:
            return True
        return Profile.objects.filter(user=user, role='Admin').exists()
