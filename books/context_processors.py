"""Template context processors."""


def site_context(request):
    """Inject notifications and role info into every template."""
    ctx = {
        'unread_notifications': 0,
        'is_librarian': False,
        'is_super_admin': False,
    }
    if request.user.is_authenticated:
        from .permissions import is_librarian, user_has_role
        from .constants import ROLE_SUPER_ADMIN
        from .models import Notification

        ctx['unread_notifications'] = Notification.objects.filter(
            user=request.user, is_read=False,
        ).count()
        ctx['is_librarian'] = is_librarian(request.user)
        ctx['is_super_admin'] = (
            request.user.is_superuser
            or user_has_role(request.user, ROLE_SUPER_ADMIN)
        )
    return ctx
