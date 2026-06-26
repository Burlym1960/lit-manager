"""Signal handlers for notifications and fines."""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .constants import (
    FINE_PER_DAY,
    NOTIFICATION_BOOK_ADDED,
    NOTIFICATION_BORROW,
    NOTIFICATION_DUE_SOON,
    NOTIFICATION_OVERDUE,
    NOTIFICATION_RETURN,
    NOTIFICATION_USER_REGISTERED,
)
from .models import Book, BorrowRecord, Fine, Member, Notification

User = get_user_model()


def _notify_staff(message, notification_type):
    """Create notifications for all staff users."""
    staff = User.objects.filter(is_staff=True, is_active=True)
    for user in staff:
        Notification.objects.create(
            user=user, message=message, notification_type=notification_type,
        )


def _notify_user(user, message, notification_type):
    if user and user.is_authenticated:
        Notification.objects.create(
            user=user, message=message, notification_type=notification_type,
        )


@receiver(post_save, sender=BorrowRecord)
def handle_borrow_notifications(sender, instance, created, **kwargs):
    if created:
        msg = f'{instance.member.name} borrowed "{instance.book.title}". Due {instance.due_date}.'
        _notify_staff(msg, NOTIFICATION_BORROW)
        if instance.member.user:
            _notify_user(
                instance.member.user,
                f'You borrowed "{instance.book.title}". Due {instance.due_date}.',
                NOTIFICATION_BORROW,
            )
    elif instance.return_date:
        msg = f'"{instance.book.title}" returned by {instance.member.name}.'
        _notify_staff(msg, NOTIFICATION_RETURN)
        if instance.member.user:
            _notify_user(
                instance.member.user,
                f'You returned "{instance.book.title}". Thank you!',
                NOTIFICATION_RETURN,
            )
        if instance.return_date > instance.due_date:
            days = (instance.return_date - instance.due_date).days
            amount = Decimal(str(days * FINE_PER_DAY))
            Fine.objects.get_or_create(
                borrow_record=instance,
                defaults={'amount': amount, 'days_overdue': days},
            )


@receiver(post_save, sender=Book)
def handle_book_added(sender, instance, created, **kwargs):
    if created:
        _notify_staff(f'New book added: "{instance.title}" by {instance.author}.', NOTIFICATION_BOOK_ADDED)


@receiver(post_save, sender=Member)
def handle_member_registered(sender, instance, created, **kwargs):
    if created:
        _notify_staff(f'New member registered: {instance.name}.', NOTIFICATION_USER_REGISTERED)


def check_overdue_notifications():
    """Callable from management command or dashboard load."""
    overdue = BorrowRecord.objects.filter(
        return_date__isnull=True, due_date__lt=date.today(),
    ).select_related('member', 'book')
    for record in overdue:
        msg = f'OVERDUE: "{record.book.title}" — {record.member.name} ({record.days_overdue()} days)'
        _notify_staff(msg, NOTIFICATION_OVERDUE)
        if record.member.user:
            existing = Notification.objects.filter(
                user=record.member.user,
                notification_type=NOTIFICATION_OVERDUE,
                message__icontains=record.book.title,
                is_read=False,
            ).exists()
            if not existing:
                _notify_user(record.member.user, msg, NOTIFICATION_OVERDUE)

    due_soon_cutoff = date.today() + timedelta(days=3)
    due_soon = BorrowRecord.objects.filter(
        return_date__isnull=True,
        due_date__gt=date.today(),
        due_date__lte=due_soon_cutoff,
    ).select_related('member', 'book')
    for record in due_soon:
        if record.member.user:
            msg = f'Due soon: "{record.book.title}" — return by {record.due_date}'
            existing = Notification.objects.filter(
                user=record.member.user,
                notification_type=NOTIFICATION_DUE_SOON,
                message__icontains=record.book.title,
                is_read=False,
            ).exists()
            if not existing:
                _notify_user(record.member.user, msg, NOTIFICATION_DUE_SOON)
