"""
AI-powered library assistant with OpenAI/Gemini API support
and intelligent rule-based fallbacks when no API key is configured.
"""

import json
import os
from datetime import date

from django.conf import settings
from django.db.models import Q

from .models import Book, BorrowRecord


def _get_openai_client():
    """Return OpenAI client if API key is configured."""
    api_key = getattr(settings, 'OPENAI_API_KEY', '') or os.environ.get('OPENAI_API_KEY', '')
    if not api_key:
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=api_key)
    except ImportError:
        return None


def _call_openai(prompt, system_message='You are a helpful library assistant.'):
    """Send a prompt to OpenAI and return the response text."""
    client = _get_openai_client()
    if not client:
        return None
    try:
        response = client.chat.completions.create(
            model=getattr(settings, 'OPENAI_MODEL', 'gpt-4o-mini'),
            messages=[
                {'role': 'system', 'content': system_message},
                {'role': 'user', 'content': prompt},
            ],
            max_tokens=500,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None


def _call_gemini(prompt):
    """Send a prompt to Google Gemini and return the response text."""
    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        return None


def _call_ai(prompt, system_message='You are a helpful library assistant.'):
    """Try OpenAI first, then Gemini, then return None for fallback."""
    result = _call_openai(prompt, system_message)
    if result:
        return result
    return _call_gemini(f'{system_message}\n\n{prompt}')


def _book_to_dict(book):
    """Serialize a book for JSON API responses."""
    return {
        'id': book.pk,
        'title': book.title,
        'author': book.author,
        'genre': book.get_genre_display(),
        'available': book.available_copies,
        'url': f'/books/{book.pk}/',
    }


def recommend_by_genre(genre):
    """
    Recommend books from the library catalog by genre.
    Uses AI to curate picks when an API key is available.
    """
    genre_key = genre.lower().replace(' ', '-')
    books = list(
        Book.objects.filter(
            Q(genre__icontains=genre_key) | Q(genre__icontains=genre)
        ).filter(available_copies__gt=0)[:10]
    )

    if not books:
        books = list(Book.objects.filter(available_copies__gt=0)[:5])

    if not books:
        return []

    ai = _call_ai(
        f'From this library catalog, pick the best 3 books for someone who loves '
        f'"{genre}" genre. Respond with only a JSON array of titles.\n'
        f'Books: {json.dumps([b.title for b in books])}',
    )

    if ai:
        try:
            titles = json.loads(ai.strip('`').replace('json', '').strip())
            matched = [b for b in books if b.title in titles]
            if matched:
                return [_book_to_dict(b) for b in matched[:5]]
        except (json.JSONDecodeError, TypeError):
            pass

    return [_book_to_dict(b) for b in books[:5]]


def chat_with_assistant(message):
    """
    Answer library questions via AI or rule-based logic.
    Handles availability, overdue, recommendations, and author queries.
    """
    lower = message.lower()

    # Rule-based handlers for common queries (always work offline)
    if 'available' in lower or 'in stock' in lower:
        available = Book.objects.filter(available_copies__gt=0).count()
        total = Book.objects.count()
        titles = list(
            Book.objects.filter(available_copies__gt=0).values_list('title', flat=True)[:5]
        )
        sample = ', '.join(titles) if titles else 'none right now'
        return (
            f'We have {available} of {total} titles available to borrow. '
            f'Some available books: {sample}.'
        )

    if 'overdue' in lower:
        overdue = BorrowRecord.objects.filter(
            return_date__isnull=True,
            due_date__lt=date.today(),
        ).select_related('member', 'book')[:5]
        if not overdue:
            return 'Great news — no books are currently overdue!'
        lines = [
            f'• "{r.book.title}" borrowed by {r.member.name} (due {r.due_date})'
            for r in overdue
        ]
        return 'Overdue books:\n' + '\n'.join(lines)

    if 'fantasy' in lower or 'recommend' in lower:
        recs = recommend_by_genre('fantasy' if 'fantasy' in lower else 'fiction')
        if recs:
            titles = ', '.join(r['title'] for r in recs[:3])
            return f'I recommend: {titles}. Visit their detail pages to borrow!'
        return 'Browse our catalog — we have wonderful books across many genres!'

    if 'author' in lower:
        for book in Book.objects.all()[:50]:
            if book.author.lower() in lower:
                others = Book.objects.filter(author__icontains=book.author)[:5]
                titles = ', '.join(b.title for b in others)
                return f'Books by {book.author}: {titles}'

    # AI fallback for open-ended questions
    catalog_context = list(
        Book.objects.values('title', 'author', 'genre', 'available_copies')[:20]
    )
    ai_reply = _call_ai(
        f'User question: "{message}"\n\n'
        f'Library catalog sample: {json.dumps(catalog_context)}\n'
        f'Answer concisely as a friendly library assistant. '
        f'Only mention books from the catalog.',
    )
    if ai_reply:
        return ai_reply

    return (
        'I can help with book availability, overdue items, recommendations, and author searches. '
        'Try asking "What books are available?" or "Recommend a fantasy book."'
    )


def generate_book_summary(book):
    """Generate a short AI summary or use the stored description."""
    if book.description and len(book.description) > 100:
        ai = _call_ai(
            f'Summarize this book in 2-3 engaging sentences for a library catalog:\n'
            f'Title: {book.title}\nAuthor: {book.author}\n'
            f'Description: {book.description}',
        )
        if ai:
            return ai

    ai = _call_ai(
        f'Write a compelling 2-3 sentence summary for this library book '
        f'(do not invent specific plot details if unknown):\n'
        f'Title: {book.title}\nAuthor: {book.author}\nGenre: {book.get_genre_display()}',
    )
    if ai:
        return ai

    return (
        f'"{book.title}" by {book.author} is a captivating '
        f'{book.get_genre_display().lower()} title in our collection. '
        f'{"Borrow a copy today!" if book.can_borrow() else "Currently all copies are on loan."}'
    )


def suggest_similar_books(book):
    """Suggest similar books based on genre and author."""
    similar = Book.objects.filter(
        Q(genre=book.genre) | Q(author=book.author)
    ).exclude(pk=book.pk).filter(available_copies__gt=0)[:6]

    if not similar.exists():
        similar = Book.objects.exclude(pk=book.pk).filter(
            available_copies__gt=0
        )[:4]

    return [_book_to_dict(b) for b in similar]


def recommend_by_topic(topic):
    """Recommend books based on a natural-language topic query."""
    topic_lower = topic.lower()
    keywords = topic_lower.replace('suggest books about', '').replace('books about', '').strip()

    books = list(
        Book.objects.filter(
            Q(title__icontains=keywords)
            | Q(author__icontains=keywords)
            | Q(description__icontains=keywords)
            | Q(genre__icontains=keywords)
            | Q(category__name__icontains=keywords)
        ).filter(available_copies__gt=0).distinct()[:12]
    )

    topic_map = {
        'entrepreneur': 'business',
        'business': 'business',
        'startup': 'business',
        'science': 'science',
        'fiction': 'fiction',
        'romance': 'romance',
        'history': 'history',
        'education': 'education',
        'self': 'self-help',
    }
    for key, genre in topic_map.items():
        if key in keywords and not books:
            books = list(Book.objects.filter(genre=genre, available_copies__gt=0)[:8])

    if not books:
        books = list(Book.objects.filter(available_copies__gt=0).order_by('-average_rating')[:5])

    catalog = [{'title': b.title, 'author': b.author, 'genre': b.get_genre_display()} for b in books]
    ai = _call_ai(
        f'User wants book recommendations about: "{topic}"\n'
        f'Available catalog: {json.dumps(catalog)}\n'
        f'Recommend 3-5 books from the catalog with a brief reason for each. Be concise and friendly.',
    )
    return {
        'reply': ai or _format_topic_fallback(books, topic),
        'recommendations': [_book_to_dict(b) for b in books[:5]],
    }


def _format_topic_fallback(books, topic):
    if not books:
        return f'No books found matching "{topic}". Try browsing our full catalog.'
    titles = ', '.join(f'"{b.title}"' for b in books[:3])
    return f'Based on your interest in {topic}, I recommend: {titles}. All are available to borrow!'
