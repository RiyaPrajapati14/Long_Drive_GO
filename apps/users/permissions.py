from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission


def get_effective_role(user):
    """Resolve effective role, treating Django superusers as admin."""
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser or getattr(user, 'role', None) == 'admin':
        return 'admin'
    if getattr(user, 'role', None) == 'staff':
        return 'staff'
    return 'customer'


def get_dashboard_url_for_role(user):
    """Return default landing URL for an authenticated user's role."""
    role = get_effective_role(user)
    if role == 'admin':
        return '/admin-panel/'
    if role == 'staff':
        return '/staff/'
    return '/dashboard/'


def role_required(*allowed_roles):
    """Decorator for HTML views requiring specific LongDriveGo user roles."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if get_effective_role(request.user) not in allowed_roles:
                raise PermissionDenied('You do not have permission to access this area.')
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


class IsAdminRole(BasePermission):
    """Allow access only to admin users."""

    def has_permission(self, request, view):
        return get_effective_role(request.user) == 'admin'


class IsStaffOrAdminRole(BasePermission):
    """Allow access to staff members and admins."""

    def has_permission(self, request, view):
        return get_effective_role(request.user) in ('staff', 'admin')


class IsCustomerRole(BasePermission):
    """Allow access to customer accounts."""

    def has_permission(self, request, view):
        return get_effective_role(request.user) == 'customer'


class IsOwnerOrStaffOrAdmin(BasePermission):
    """Allow object access to its customer/user owner, staff, or admin."""

    def has_object_permission(self, request, view, obj):
        if get_effective_role(request.user) in ('staff', 'admin'):
            return True
        owner = getattr(obj, 'customer', None) or getattr(obj, 'user', None)
        return owner == request.user
