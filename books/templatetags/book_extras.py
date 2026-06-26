import re
from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(name='highlight')
def highlight(text, search):
    """Highlight search terms in text with a styled mark element."""
    if not search or not text:
        return text
    pattern = re.compile(re.escape(search), re.IGNORECASE)
    return mark_safe(
        pattern.sub(
            lambda m: f'<mark class="search-highlight">{escape(m.group())}</mark>',
            escape(str(text)),
        )
    )


@register.filter(name='genre_badge_class')
def genre_badge_class(genre):
    """Return a CSS class variant for genre badges."""
    mapping = {
        'fiction': 'genre-fiction',
        'mystery': 'genre-mystery',
        'romance': 'genre-romance',
        'sci-fi': 'genre-scifi',
        'fantasy': 'genre-fantasy',
        'biography': 'genre-bio',
        'history': 'genre-history',
        'self-help': 'genre-selfhelp',
        'poetry': 'genre-poetry',
        'children': 'genre-children',
    }
    return mapping.get(genre, 'genre-default')
