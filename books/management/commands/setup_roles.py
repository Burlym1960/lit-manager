from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from books.models import Book, Member, BorrowRecord, Category
from books.constants import ROLE_LIBRARIAN, ROLE_MEMBER, ROLE_SUPER_ADMIN


CATEGORIES = [
    ('Technology', 'technology', 'bi-laptop', '#6B8EAE'),
    ('Business', 'business', 'bi-briefcase', '#C9A86A'),
    ('Science', 'science', 'bi-bezier2', '#7BAE7F'),
    ('History', 'history', 'bi-hourglass', '#B8956A'),
    ('Romance', 'romance', 'bi-heart', '#D4A5A5'),
    ('Education', 'education', 'bi-mortarboard', '#8E9AAF'),
    ('Self Help', 'self-help', 'bi-lightbulb', '#E8DCCB'),
    ('Fiction', 'fiction', 'bi-book', '#C9A86A'),
]


class Command(BaseCommand):
    help = 'Create roles, permissions, and default categories'

    def handle(self, *args, **options):
        for name, slug, icon, color in CATEGORIES:
            Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon, 'color': color},
            )
        self.stdout.write(self.style.SUCCESS(f'Categories ready ({len(CATEGORIES)}).'))

        super_admin, _ = Group.objects.get_or_create(name=ROLE_SUPER_ADMIN)
        librarian, _ = Group.objects.get_or_create(name=ROLE_LIBRARIAN)
        member, _ = Group.objects.get_or_create(name=ROLE_MEMBER)

        book_ct = ContentType.objects.get_for_model(Book)
        member_ct = ContentType.objects.get_for_model(Member)
        borrow_ct = ContentType.objects.get_for_model(BorrowRecord)

        perms = {
            'book': Permission.objects.filter(content_type=book_ct),
            'member': Permission.objects.filter(content_type=member_ct),
            'borrow': Permission.objects.filter(content_type=borrow_ct),
        }

        librarian.permissions.set(
            list(perms['book'].filter(codename__in=['add_book', 'change_book', 'view_book']))
            + list(perms['member'].filter(codename__in=['view_member']))
            + list(perms['borrow'].filter(codename__in=['add_borrowrecord', 'change_borrowrecord', 'view_borrowrecord']))
        )

        super_admin.permissions.set(
            list(perms['book']) + list(perms['member']) + list(perms['borrow'])
        )

        self.stdout.write(self.style.SUCCESS('Roles and permissions configured.'))
