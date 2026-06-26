from django.core.management.base import BaseCommand
from datetime import date, timedelta

from books.models import Book, Member, BorrowRecord


SAMPLE_BOOKS = [
    {
        'title': 'The Midnight Library',
        'author': 'Matt Haig',
        'isbn': '9780525559474',
        'genre': 'fiction',
        'description': 'Between life and death there is a library, and within that library, the shelves go on forever.',
        'total_copies': 3,
        'available_copies': 3,
    },
    {
        'title': 'Project Hail Mary',
        'author': 'Andy Weir',
        'isbn': '9780593135204',
        'genre': 'sci-fi',
        'description': 'A lone astronaut must save the earth from disaster in this propulsive science fiction adventure.',
        'total_copies': 2,
        'available_copies': 2,
    },
    {
        'title': 'The Name of the Wind',
        'author': 'Patrick Rothfuss',
        'isbn': '9780756404741',
        'genre': 'fantasy',
        'description': 'The riveting first-person narrative of Kvothe, a magically gifted young man who grows to be the most notorious wizard.',
        'total_copies': 4,
        'available_copies': 3,
    },
    {
        'title': 'The Silent Patient',
        'author': 'Alex Michaelides',
        'isbn': '9781250301697',
        'genre': 'mystery',
        'description': 'A woman refuses to speak after allegedly murdering her husband, and a psychotherapist is determined to uncover her motive.',
        'total_copies': 2,
        'available_copies': 1,
    },
    {
        'title': 'Becoming',
        'author': 'Michelle Obama',
        'isbn': '9781524763138',
        'genre': 'biography',
        'description': 'An intimate, powerful memoir by the former First Lady of the United States.',
        'total_copies': 3,
        'available_copies': 3,
    },
    {
        'title': 'Atomic Habits',
        'author': 'James Clear',
        'isbn': '9780735211292',
        'genre': 'self-help',
        'description': 'Tiny changes, remarkable results — an easy and proven way to build good habits and break bad ones.',
        'total_copies': 5,
        'available_copies': 4,
    },
    {
        'title': 'Pride and Prejudice',
        'author': 'Jane Austen',
        'isbn': '9780141439518',
        'genre': 'romance',
        'description': 'The classic tale of Elizabeth Bennet and Mr. Darcy in Regency England.',
        'total_copies': 3,
        'available_copies': 2,
    },
    {
        'title': 'Sapiens',
        'author': 'Yuval Noah Harari',
        'isbn': '9780062316097',
        'genre': 'history',
        'description': 'A brief history of humankind from the Stone Age to the twenty-first century.',
        'total_copies': 2,
        'available_copies': 2,
    },
]

SAMPLE_MEMBERS = [
    {'name': 'Emma Wilson', 'email': 'emma@litmanager.com', 'membership_number': 'LM-2024-001'},
    {'name': 'James Chen', 'email': 'james@litmanager.com', 'membership_number': 'LM-2024-002'},
    {'name': 'Sofia Martinez', 'email': 'sofia@litmanager.com', 'membership_number': 'LM-2024-003'},
    {'name': 'Oliver Brown', 'email': 'oliver@litmanager.com', 'membership_number': 'LM-2024-004'},
]


class Command(BaseCommand):
    help = 'Populate the database with sample books and members for demo purposes'

    def handle(self, *args, **options):
        books_created = 0
        for data in SAMPLE_BOOKS:
            _, created = Book.objects.get_or_create(isbn=data['isbn'], defaults=data)
            if created:
                books_created += 1

        members_created = 0
        members = []
        for data in SAMPLE_MEMBERS:
            member, created = Member.objects.get_or_create(
                membership_number=data['membership_number'], defaults=data,
            )
            members.append(member)
            if created:
                members_created += 1

        # Create sample borrows including one overdue
        if members and Book.objects.exists():
            book = Book.objects.first()
            if not BorrowRecord.objects.filter(member=members[0], book=book, return_date__isnull=True).exists():
                BorrowRecord.objects.create(
                    member=members[0],
                    book=book,
                    due_date=date.today() - timedelta(days=3),
                )
                book.available_copies = max(book.available_copies - 1, 0)
                book.save(update_fields=['available_copies'])

            active_book = Book.objects.filter(available_copies__gt=0).exclude(pk=book.pk).first()
            if active_book and len(members) > 1:
                BorrowRecord.objects.create(
                    member=members[1],
                    book=active_book,
                    due_date=date.today() + timedelta(days=10),
                )
                active_book.available_copies -= 1
                active_book.save(update_fields=['available_copies'])

        self.stdout.write(self.style.SUCCESS(
            f'Seeded {books_created} books and {members_created} members.'
        ))
