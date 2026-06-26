"""Class-based views for Lit Manager."""

import json
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import (
    CreateView, DeleteView, DetailView, FormView, ListView, TemplateView, UpdateView,
)

from .ai_service import (
    chat_with_assistant, generate_book_summary, recommend_by_genre,
    recommend_by_topic, suggest_similar_books,
)
from .forms import (
    BookForm, BorrowForm, IssueBookForm, MemberForm,
    MemberUserCreateForm, ReturnBookForm,
)
from .models import Book, BorrowRecord, Category, Fine, Member, Notification
from .permissions import LibrarianRequiredMixin, SuperAdminRequiredMixin
from .signals import check_overdue_notifications


def _library_stats():
    """Shared statistics for dashboard and landing."""
    active = BorrowRecord.objects.filter(return_date__isnull=True)
    return {
        'total_books': Book.objects.count(),
        'available_books': Book.objects.filter(available_copies__gt=0).count(),
        'total_members': Member.objects.filter(is_active=True).count(),
        'borrowed_books': active.count(),
        'overdue_books': active.filter(due_date__lt=date.today()).count(),
        'total_fines': Fine.objects.filter(is_paid=False).aggregate(
            t=Sum('amount'))['t'] or Decimal('0.00'),
    }


class LandingView(TemplateView):
    template_name = 'books/landing.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(_library_stats())
        ctx['active_loans'] = ctx['borrowed_books']
        ctx['categories'] = Category.objects.all()
        ctx['genres'] = Book.GENRE_CHOICES
        ctx['search_query'] = self.request.GET.get('q', '').strip()
        ctx['selected_genre'] = self.request.GET.get('genre', '').strip()
        ctx['selected_category'] = self.request.GET.get('category', '').strip()

        books = Book.objects.select_related('category').all()
        q = ctx['search_query']
        if q:
            books = books.filter(
                Q(title__icontains=q) | Q(author__icontains=q)
                | Q(isbn__icontains=q) | Q(genre__icontains=q)
                | Q(description__icontains=q) | Q(category__name__icontains=q)
            ).distinct()
        if ctx['selected_genre']:
            books = books.filter(genre=ctx['selected_genre'])
        if ctx['selected_category']:
            books = books.filter(category__slug=ctx['selected_category'])

        ctx['catalog_books'] = books[:12]
        ctx['hero_books'] = Book.objects.order_by('-created_at')[:4]
        ctx['most_borrowed'] = Book.objects.annotate(
            borrow_count=Count('borrow_records')
        ).order_by('-borrow_count')[:6]
        ctx['highest_rated'] = Book.objects.order_by('-average_rating')[:6]
        ctx['recently_added'] = Book.objects.order_by('-created_at')[:6]
        ctx['has_search'] = bool(q or ctx['selected_genre'] or ctx['selected_category'])
        return ctx


class DashboardView(LibrarianRequiredMixin, TemplateView):
    template_name = 'books/dashboard.html'

    def get_context_data(self, **kwargs):
        check_overdue_notifications()
        ctx = super().get_context_data(**kwargs)
        ctx.update(_library_stats())
        ctx['active_borrows'] = ctx['borrowed_books']
        ctx['recent_borrows'] = BorrowRecord.objects.select_related(
            'member', 'book'
        ).filter(return_date__isnull=True).order_by('-borrow_date')[:8]
        ctx['recent_returns'] = BorrowRecord.objects.select_related(
            'member', 'book'
        ).filter(return_date__isnull=False).order_by('-return_date')[:5]
        ctx['recent_books'] = Book.objects.order_by('-created_at')[:6]
        ctx['recent_members'] = Member.objects.order_by('-date_joined')[:5]
        ctx['overdue_borrows'] = BorrowRecord.objects.select_related(
            'member', 'book'
        ).filter(return_date__isnull=True, due_date__lt=date.today()).order_by('due_date')[:10]
        ctx['top_books'] = Book.objects.annotate(
            borrow_count=Count('borrow_records')
        ).order_by('-borrow_count')[:5]
        ctx['popular_genres'] = Book.objects.values('genre').annotate(
            count=Count('id')
        ).order_by('-count')[:6]

        monthly = (
            BorrowRecord.objects.annotate(month=TruncMonth('borrow_date'))
            .values('month').annotate(count=Count('id')).order_by('month')
        )
        ctx['chart_months'] = json.dumps([r['month'].strftime('%b %Y') if r['month'] else '' for r in monthly])
        ctx['chart_borrows'] = json.dumps([r['count'] for r in monthly])
        cats = Category.objects.annotate(book_count=Count('books')).order_by('-book_count')[:8]
        ctx['chart_categories'] = json.dumps([c.name for c in cats])
        ctx['chart_cat_counts'] = json.dumps([c.book_count for c in cats])
        return ctx


class BookListView(ListView):
    model = Book
    template_name = 'books/book_list.html'
    context_object_name = 'books'
    paginate_by = 12

    def get_queryset(self):
        qs = Book.objects.select_related('category').all()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(author__icontains=q)
                | Q(isbn__icontains=q) | Q(genre__icontains=q)
                | Q(category__name__icontains=q)
            ).distinct()
        genre = self.request.GET.get('genre', '').strip()
        if genre:
            qs = qs.filter(genre=genre)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['search_query'] = self.request.GET.get('q', '')
        ctx['selected_genre'] = self.request.GET.get('genre', '')
        ctx['genres'] = Book.GENRE_CHOICES
        ctx['categories'] = Category.objects.all()
        return ctx


class BookDetailView(DetailView):
    model = Book
    template_name = 'books/book_detail.html'
    context_object_name = 'book'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        book = self.object
        ctx['recent_borrows'] = BorrowRecord.objects.filter(
            book=book
        ).select_related('member').order_by('-borrow_date')[:5]
        ctx['can_borrow'] = book.can_borrow()
        ctx['related_books'] = Book.objects.filter(
            Q(genre=book.genre) | Q(category=book.category)
        ).exclude(pk=book.pk)[:4]
        return ctx


class SearchView(BookListView):
    template_name = 'books/book_search.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['search_query'] = self.request.GET.get('q', '').strip()
        ctx['has_query'] = bool(ctx['search_query'])
        ctx['total_results'] = self.get_queryset().count()
        return ctx


class BookCreateView(LibrarianRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = 'books/book_form.html'
    success_url = reverse_lazy('books:book_list')

    def form_valid(self, form):
        messages.success(self.request, f'"{form.instance.title}" added successfully.')
        return super().form_valid(form)


class BookUpdateView(LibrarianRequiredMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = 'books/book_form.html'

    def get_success_url(self):
        messages.success(self.request, f'"{self.object.title}" updated.')
        return reverse_lazy('books:book_detail', kwargs={'pk': self.object.pk})


class BookDeleteView(LibrarianRequiredMixin, DeleteView):
    model = Book
    template_name = 'books/book_confirm_delete.html'
    success_url = reverse_lazy('books:book_list')

    def form_valid(self, form):
        messages.success(self.request, f'"{self.object.title}" deleted.')
        return super().form_valid(form)


class MemberListView(ListView):
    model = Member
    template_name = 'books/member_list.html'
    context_object_name = 'members'
    paginate_by = 12

    def get_queryset(self):
        qs = Member.objects.filter(is_active=True).order_by('name')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(name__icontains=q) | Q(email__icontains=q)
                | Q(membership_number__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['search_query'] = self.request.GET.get('q', '')
        return ctx


class MemberDetailView(DetailView):
    model = Member
    template_name = 'books/member_detail.html'
    context_object_name = 'member'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        m = self.object
        ctx['active_borrows'] = m.borrow_records.filter(
            return_date__isnull=True
        ).select_related('book').order_by('due_date')
        ctx['completed_borrows'] = m.borrow_records.filter(
            return_date__isnull=False
        ).select_related('book').order_by('-return_date')[:15]
        ctx['total_borrows'] = m.borrow_records.count()
        ctx['active_count'] = m.get_active_borrows_count()
        ctx['overdue_count'] = m.get_overdue_books_count()
        ctx['unpaid_fines'] = m.get_unpaid_fines()
        ctx['total_fines'] = m.get_total_fines()
        return ctx


class MemberCreateView(SuperAdminRequiredMixin, FormView):
    form_class = MemberUserCreateForm
    template_name = 'books/member_form.html'
    success_url = reverse_lazy('books:member_list')

    def form_valid(self, form):
        form.save()
        messages.success(self.request, 'Member account created successfully.')
        return super().form_valid(form)


class MemberUpdateView(SuperAdminRequiredMixin, UpdateView):
    model = Member
    form_class = MemberForm
    template_name = 'books/member_form.html'
    success_url = reverse_lazy('books:member_list')

    def form_valid(self, form):
        messages.success(self.request, f'{form.instance.name} updated.')
        return super().form_valid(form)


class MemberDeleteView(SuperAdminRequiredMixin, DeleteView):
    model = Member
    template_name = 'books/member_confirm_delete.html'
    success_url = reverse_lazy('books:member_list')

    def form_valid(self, form):
        messages.success(self.request, f'{self.object.name} removed.')
        return super().form_valid(form)


@method_decorator(login_required, name='dispatch')
class BorrowBookView(FormView):
    form_class = BorrowForm
    template_name = 'books/borrow_book.html'

    def dispatch(self, request, *args, **kwargs):
        self.book = get_object_or_404(Book, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kw = super().get_form_kwargs()
        kw['book'] = self.book
        return kw

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['book'] = self.book
        return ctx

    def form_valid(self, form):
        if not self.book.can_borrow():
            messages.error(self.request, 'Book unavailable.')
            return self.form_invalid(form)
        borrow = form.save(commit=False)
        borrow.book = self.book
        borrow.issued_by = self.request.user
        borrow.save()
        self.book.available_copies = max(self.book.available_copies - 1, 0)
        self.book.save(update_fields=['available_copies'])
        messages.success(self.request, f'Borrowed! Due {borrow.due_date}.')
        return redirect('books:book_detail', pk=self.book.pk)


class IssueBookView(LibrarianRequiredMixin, CreateView):
    model = BorrowRecord
    form_class = IssueBookForm
    template_name = 'books/issue_book.html'
    success_url = reverse_lazy('books:dashboard')

    def form_valid(self, form):
        borrow = form.save(commit=False)
        borrow.issued_by = self.request.user
        borrow.save()
        book = borrow.book
        book.available_copies = max(book.available_copies - 1, 0)
        book.save(update_fields=['available_copies'])
        messages.success(
            self.request,
            f'Issued "{book.title}" to {borrow.member.name}.',
        )
        return redirect(self.success_url)


@method_decorator(login_required, name='dispatch')
class ReturnBookView(FormView):
    form_class = ReturnBookForm
    template_name = 'books/return_book.html'

    def dispatch(self, request, *args, **kwargs):
        self.borrow = get_object_or_404(
            BorrowRecord, pk=kwargs['pk'], return_date__isnull=True,
        )
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['borrow'] = self.borrow
        ctx['is_overdue'] = self.borrow.is_overdue()
        ctx['fine_amount'] = self.borrow.calculate_fine_amount()
        ctx['days_overdue'] = self.borrow.days_overdue()
        return ctx

    def form_valid(self, form):
        self.borrow.return_date = form.cleaned_data['return_date']
        self.borrow.save()
        book = self.borrow.book
        book.available_copies += 1
        book.save(update_fields=['available_copies'])
        if self.borrow.return_date > self.borrow.due_date:
            days = (self.borrow.return_date - self.borrow.due_date).days
            Fine.objects.get_or_create(
                borrow_record=self.borrow,
                defaults={'amount': self.borrow.calculate_fine_amount(), 'days_overdue': days},
            )
            messages.warning(self.request, f'Late fee applied: ${self.borrow.calculate_fine_amount():.2f}')
        else:
            messages.success(self.request, f'"{book.title}" returned successfully.')
        return redirect('books:dashboard')


class BorrowHistoryView(LibrarianRequiredMixin, ListView):
    model = BorrowRecord
    template_name = 'books/borrow_history.html'
    context_object_name = 'borrows'
    paginate_by = 20

    def get_queryset(self):
        return BorrowRecord.objects.select_related('member', 'book').order_by('-borrow_date')


class OverdueBooksView(LibrarianRequiredMixin, ListView):
    model = BorrowRecord
    template_name = 'books/overdue_books.html'
    context_object_name = 'overdue_borrows'
    paginate_by = 20

    def get_queryset(self):
        return BorrowRecord.objects.filter(
            return_date__isnull=True, due_date__lt=date.today(),
        ).select_related('member', 'book').order_by('due_date')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['overdue_count'] = self.get_queryset().count()
        return ctx


class AIAssistantView(TemplateView):
    template_name = 'books/ai_assistant.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['genres'] = Book.GENRE_CHOICES
        ctx['books'] = Book.objects.order_by('title')[:50]
        return ctx


class NotificationsView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'books/notifications.html'
    context_object_name = 'notifications'
    paginate_by = 20

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')


# --- API endpoints ---

class SearchAutocompleteAPIView(View):
    def get(self, request):
        q = request.GET.get('q', '').strip()
        if len(q) < 2:
            return JsonResponse({'results': []})
        books = Book.objects.filter(
            Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q)
        )[:8]
        return JsonResponse({'results': [
            {'title': b.title, 'author': b.author, 'url': f'/books/{b.pk}/'}
            for b in books
        ]})


class AIChatAPIView(View):
    def post(self, request):
        msg = request.POST.get('message', '').strip()
        if not msg:
            return JsonResponse({'error': 'Message required'}, status=400)
        return JsonResponse({'reply': chat_with_assistant(msg)})


class AIRecommendAPIView(View):
    def post(self, request):
        genre = request.POST.get('genre', '').strip()
        if not genre:
            return JsonResponse({'error': 'Genre required'}, status=400)
        return JsonResponse({'recommendations': recommend_by_genre(genre)})


class AIRecommendTopicAPIView(View):
    def post(self, request):
        topic = request.POST.get('topic', '').strip()
        if not topic:
            return JsonResponse({'error': 'Topic required'}, status=400)
        result = recommend_by_topic(topic)
        return JsonResponse(result)


class AISummaryAPIView(View):
    def post(self, request):
        book_id = request.POST.get('book_id')
        book = get_object_or_404(Book, pk=book_id)
        return JsonResponse({'summary': generate_book_summary(book), 'book_title': book.title})


class AISimilarAPIView(View):
    def post(self, request):
        book = get_object_or_404(Book, pk=request.POST.get('book_id'))
        return JsonResponse({'suggestions': suggest_similar_books(book)})


class NotificationMarkReadAPIView(LoginRequiredMixin, View):
    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return JsonResponse({'ok': True})
