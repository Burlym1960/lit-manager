"""Role-based access control mixins using Django Groups."""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied

from .constants import ROLE_LIBRARIAN, ROLE_SUPER_ADMIN


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Require user to belong to one of the allowed roles (groups)."""

    allowed_roles = ()
    permission_denied_message = 'You do not have permission to access this page.'

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        if not self.allowed_roles:
            return True
        return user.groups.filter(name__in=self.allowed_roles).exists()

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return LoginRequiredMixin.handle_no_permission(self)
        raise PermissionDenied(self.permission_denied_message)


class LibrarianRequiredMixin(RoleRequiredMixin):
    """Super Admin or Librarian access."""

    allowed_roles = (ROLE_SUPER_ADMIN, ROLE_LIBRARIAN)


class SuperAdminRequiredMixin(RoleRequiredMixin):
    """Super Admin only."""

    allowed_roles = (ROLE_SUPER_ADMIN,)


def user_has_role(user, *roles):
    """Check if user has any of the given roles."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name__in=roles).exists()


def is_librarian(user):
    return user_has_role(user, ROLE_SUPER_ADMIN, ROLE_LIBRARIAN)


def is_member_only(user):
    return user_has_role(user, 'Member') and not is_librarian(user)
