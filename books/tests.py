from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from .forms import BorrowForm
from .models import Book, Member, BorrowRecord


class BookModelTests(TestCase):
    """Test Book model business logic."""

    def test_can_borrow_when_available(self):
        book = Book.objects.create(
            title='Django Unleashed',
            author='Andrew Pinkham',
            isbn='9780321985078',
            genre='fiction',
            total_copies=3,
            available_copies=2,
        )
        self.assertTrue(book.can_borrow())

    def test_cannot_borrow_when_unavailable(self):
        book = Book.objects.create(
            title='Empty Shelf',
            author='No One',
            isbn='9780000000000',
            genre='fiction',
            total_copies=1,
            available_copies=0,
        )
        self.assertFalse(book.can_borrow())

    def test_cover_display_url_uses_open_library(self):
        book = Book.objects.create(
            title='Test Book', author='Author', isbn='9780525559474',
            genre='fiction', total_copies=1, available_copies=1,
        )
        self.assertIn('openlibrary.org', book.cover_display_url)


class BookListViewTests(TestCase):
    """Test book list and search views."""

    def setUp(self):
        Book.objects.create(
            title='Python Basics', author='Alice', isbn='9781111111111',
            genre='fiction', total_copies=2, available_copies=2,
        )
        Book.objects.create(
            title='Advanced Django', author='Bob', isbn='9782222222222',
            genre='mystery', total_copies=1, available_copies=1,
        )

    def test_book_list_status_code(self):
        response = self.client.get(reverse('books:book_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Books')

    def test_book_search_filters_results(self):
        response = self.client.get(reverse('books:book_search'), {'q': 'Django'})
        self.assertContains(response, 'Advanced')
        self.assertContains(response, 'Django')
        self.assertNotContains(response, 'Python Basics')


class BorrowFormTests(TestCase):
    """Test borrow form validation."""

    def setUp(self):
        self.member = Member.objects.create(
            name='Test Member', email='test@example.com', membership_number='M001',
        )
        self.book = Book.objects.create(
            title='Borrowed Book', author='Author', isbn='9783333333333',
            genre='romance', total_copies=1, available_copies=0,
        )

    def test_borrow_form_rejects_unavailable_book(self):
        form = BorrowForm(
            data={
                'member': self.member.pk,
                'due_date': date.today() + timedelta(days=7),
            },
            book=self.book,
        )
        self.assertFalse(form.is_valid())
        self.assertTrue(
            any('no available copies' in err for err in form.non_field_errors())
        )


class BorrowWorkflowTests(TestCase):
    """Test complete borrow and return workflow."""

    def setUp(self):
        self.user = User.objects.create_user(username='librarian', password='testpass123')
        self.client = Client()
        self.client.login(username='librarian', password='testpass123')
        self.member = Member.objects.create(
            name='Jane Reader', email='jane@example.com', membership_number='LM-001',
        )
        self.book = Book.objects.create(
            title='The Great Novel', author='Famous Author', isbn='9784444444444',
            genre='fiction', total_copies=2, available_copies=2,
        )

    def test_borrow_decreases_available_copies(self):
        response = self.client.post(
            reverse('books:borrow_book', kwargs={'pk': self.book.pk}),
            {
                'member': self.member.pk,
                'due_date': (date.today() + timedelta(days=14)).isoformat(),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1)
        self.assertTrue(
            BorrowRecord.objects.filter(
                member=self.member, book=self.book, return_date__isnull=True,
            ).exists()
        )

    def test_return_increases_available_copies(self):
        borrow = BorrowRecord.objects.create(
            member=self.member,
            book=self.book,
            due_date=date.today() + timedelta(days=14),
        )
        self.book.available_copies = 1
        self.book.save()

        response = self.client.post(
            reverse('books:return_book', kwargs={'pk': borrow.pk}),
            {'return_date': date.today().isoformat()},
        )
        self.assertEqual(response.status_code, 302)
        self.book.refresh_from_db()
        borrow.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)
        self.assertIsNotNone(borrow.return_date)
