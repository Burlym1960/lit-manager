from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum


class Category(models.Model):
    """Book category for catalog organization."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, default='bi-book')
    color = models.CharField(max_length=7, default='#C9A86A')

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Book(models.Model):
    """Library book with inventory and metadata."""

    GENRE_CHOICES = [
        ('fiction', 'Fiction'),
        ('mystery', 'Mystery'),
        ('romance', 'Romance'),
        ('sci-fi', 'Science Fiction'),
        ('fantasy', 'Fantasy'),
        ('biography', 'Biography'),
        ('history', 'History'),
        ('self-help', 'Self-Help'),
        ('poetry', 'Poetry'),
        ('children', "Children's"),
        ('technology', 'Technology'),
        ('business', 'Business'),
        ('science', 'Science'),
        ('education', 'Education'),
    ]

    title = models.CharField(max_length=255, db_index=True)
    author = models.CharField(max_length=255, db_index=True)
    isbn = models.CharField(max_length=13, unique=True, verbose_name='ISBN', db_index=True)
    genre = models.CharField(max_length=100, choices=GENRE_CHOICES, default='fiction')
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books',
    )
    description = models.TextField(blank=True, null=True)
    cover_image = models.ImageField(upload_to='book_covers/', blank=True, null=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=4.0)
    published_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def can_borrow(self):
        return self.available_copies > 0

    def get_borrow_count(self):
        return self.borrow_records.count()

    def get_active_borrow_count(self):
        return self.borrow_records.filter(return_date__isnull=True).count()

    @property
    def cover_display_url(self):
        if self.cover_image:
            return self.cover_image.url
        clean_isbn = self.isbn.replace('-', '').strip()
        if clean_isbn:
            return f'https://covers.openlibrary.org/b/isbn/{clean_isbn}-L.jpg?default=false'
        return self.get_genre_placeholder_url()

    def get_hero_cover_url(self):
        if self.cover_image:
            return self.cover_image.url
        clean_isbn = self.isbn.replace('-', '').strip()
        if clean_isbn:
            return f'https://covers.openlibrary.org/b/isbn/{clean_isbn}-L.jpg?default=false'
        return self.get_genre_placeholder_url(hd=True)

    def get_genre_placeholder_url(self, hd=False):
        size = 'w=900&q=90' if hd else 'w=600&q=85'
        base = 'https://images.unsplash.com'
        placeholders = {
            'fiction': f'{base}/photo-1512820790803-83ca734da794?{size}&auto=format&fit=crop',
            'technology': f'{base}/photo-1517694712202-14dd563ef3ec?{size}&auto=format&fit=crop',
            'business': f'{base}/photo-1454165804606-c3d57bc86b40?{size}&auto=format&fit=crop',
            'science': f'{base}/photo-1532094349884-543bc11b234d?{size}&auto=format&fit=crop',
            'history': f'{base}/photo-1524995997942-a1c2e315a42f?{size}&auto=format&fit=crop',
            'romance': f'{base}/photo-1516979187457-637abb4f9353?{size}&auto=format&fit=crop',
            'education': f'{base}/photo-1503676260728-1c00da094a0b?{size}&auto=format&fit=crop',
            'self-help': f'{base}/photo-1456513080510-7bf3a84b82f8?{size}&auto=format&fit=crop',
        }
        return placeholders.get(self.genre, placeholders['fiction'])

    @property
    def genre_placeholder_hd_url(self):
        return self.get_genre_placeholder_url(hd=True)

    def get_category_display_name(self):
        if self.category:
            return self.category.name
        return self.get_genre_display()


class Member(models.Model):
    """Library member linked to an optional Django user account."""

    ROLE_CHOICES = [
        ('member', 'Member'),
        ('librarian', 'Librarian'),
        ('super_admin', 'Super Admin'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='member_profile',
    )
    name = models.CharField(max_length=255, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    phone_number = models.CharField(max_length=20, blank=True, default='')
    membership_number = models.CharField(max_length=50, unique=True, db_index=True)
    profile_picture = models.ImageField(upload_to='member_profiles/', blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')
    date_joined = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.membership_number})'

    def get_active_borrows_count(self):
        return self.borrow_records.filter(return_date__isnull=True).count()

    def get_overdue_books_count(self):
        return self.borrow_records.filter(
            return_date__isnull=True, due_date__lt=date.today(),
        ).count()

    def get_total_fines(self):
        total = self.borrow_records.filter(
            fines__is_paid=False,
        ).aggregate(total=Sum('fines__amount'))['total']
        return total or Decimal('0.00')

    def get_unpaid_fines(self):
        return Fine.objects.filter(
            borrow_record__member=self, is_paid=False,
        ).select_related('borrow_record__book')


class BorrowRecord(models.Model):
    """Tracks book loans between members and the library."""

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='borrow_records')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrow_records')
    borrow_date = models.DateField(default=date.today)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='issued_borrows',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-borrow_date']

    def __str__(self):
        status = 'Returned' if self.return_date else 'Active'
        return f'{self.member.name} — {self.book.title} ({status})'

    def is_overdue(self):
        return self.return_date is None and self.due_date < date.today()

    def days_overdue(self):
        if self.return_date or not self.is_overdue():
            return 0
        return (date.today() - self.due_date).days

    def days_until_due(self):
        if self.return_date:
            return 0
        return (self.due_date - date.today()).days

    def is_due_soon(self):
        if self.return_date:
            return False
        return 0 < self.days_until_due() <= 3

    def calculate_fine_amount(self):
        from .constants import FINE_PER_DAY
        days = self.days_overdue()
        if self.return_date and self.return_date > self.due_date:
            days = (self.return_date - self.due_date).days
        return Decimal(str(max(days, 0) * FINE_PER_DAY))

    def save(self, *args, **kwargs):
        if not self.due_date:
            self.due_date = date.today() + timedelta(days=14)
        super().save(*args, **kwargs)


class Fine(models.Model):
    """Late fee associated with an overdue borrow."""

    borrow_record = models.ForeignKey(
        BorrowRecord, on_delete=models.CASCADE, related_name='fines',
    )
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    days_overdue = models.PositiveIntegerField(default=0)
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Fine ${self.amount} — {self.borrow_record}'


class Notification(models.Model):
    """User notification for library events."""

    NOTIFICATION_TYPES = [
        ('borrow', 'Book Borrowed'),
        ('return', 'Book Returned'),
        ('overdue', 'Overdue Book'),
        ('due_soon', 'Due Soon'),
        ('book_added', 'Book Added'),
        ('user_registered', 'User Registered'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='notifications', null=True, blank=True,
    )
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_notification_type_display()}: {self.message[:50]}'
