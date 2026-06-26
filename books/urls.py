from django.urls import path
from . import views

app_name = 'books'

urlpatterns = [
    path('', views.LandingView.as_view(), name='landing'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    path('books/', views.BookListView.as_view(), name='book_list'),
    path('books/add/', views.BookCreateView.as_view(), name='book_add'),
    path('books/<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),
    path('books/<int:pk>/edit/', views.BookUpdateView.as_view(), name='book_edit'),
    path('books/<int:pk>/delete/', views.BookDeleteView.as_view(), name='book_delete'),
    path('books/<int:pk>/borrow/', views.BorrowBookView.as_view(), name='borrow_book'),

    path('members/', views.MemberListView.as_view(), name='member_list'),
    path('members/add/', views.MemberCreateView.as_view(), name='member_add'),
    path('members/<int:pk>/', views.MemberDetailView.as_view(), name='member_detail'),
    path('members/<int:pk>/edit/', views.MemberUpdateView.as_view(), name='member_edit'),
    path('members/<int:pk>/delete/', views.MemberDeleteView.as_view(), name='member_delete'),

    path('issue/', views.IssueBookView.as_view(), name='issue_book'),
    path('borrows/<int:pk>/return/', views.ReturnBookView.as_view(), name='return_book'),
    path('history/', views.BorrowHistoryView.as_view(), name='borrow_history'),
    path('overdue/', views.OverdueBooksView.as_view(), name='overdue_books'),
    path('notifications/', views.NotificationsView.as_view(), name='notifications'),

    path('search/', views.SearchView.as_view(), name='book_search'),
    path('ai/', views.AIAssistantView.as_view(), name='ai_assistant'),

    path('api/search/autocomplete/', views.SearchAutocompleteAPIView.as_view(), name='search_autocomplete'),
    path('api/ai/chat/', views.AIChatAPIView.as_view(), name='ai_chat'),
    path('api/ai/recommend/', views.AIRecommendAPIView.as_view(), name='ai_recommend'),
    path('api/ai/recommend-topic/', views.AIRecommendTopicAPIView.as_view(), name='ai_recommend_topic'),
    path('api/ai/summary/', views.AISummaryAPIView.as_view(), name='ai_summary'),
    path('api/ai/similar/', views.AISimilarAPIView.as_view(), name='ai_similar'),
    path('api/notifications/read/', views.NotificationMarkReadAPIView.as_view(), name='notifications_read'),
]
