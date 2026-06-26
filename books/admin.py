from django.contrib import admin
from django.utils.html import format_html

from .models import Book, BorrowRecord, Category, Fine, Member, Notification


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'color')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'isbn', 'category', 'genre', 'total_copies', 'available_copies', 'average_rating')
    list_filter = ('genre', 'category', 'created_at')
    search_fields = ('title', 'author', 'isbn', 'description')
    ordering = ('-created_at',)
    autocomplete_fields = ('category',)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'membership_number', 'role', 'phone_number', 'date_joined', 'is_active')
    list_filter = ('role', 'is_active', 'date_joined')
    search_fields = ('name', 'email', 'membership_number', 'phone_number')


@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = ('member', 'book', 'borrow_date', 'due_date', 'return_date', 'status_badge')
    list_filter = ('borrow_date', 'due_date', 'return_date')
    search_fields = ('member__name', 'book__title', 'book__isbn')
    autocomplete_fields = ('member', 'book')

    @admin.display(description='Status')
    def status_badge(self, obj):
        if obj.return_date:
            return format_html('<span style="color:#6b9080">Returned</span>')
        if obj.is_overdue():
            return format_html('<span style="color:#d4756e;font-weight:600">Overdue</span>')
        return format_html('<span style="color:#c9a86a">Active</span>')


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ('borrow_record', 'amount', 'days_overdue', 'is_paid', 'created_at')
    list_filter = ('is_paid',)
    search_fields = ('borrow_record__member__name', 'borrow_record__book__title')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'message', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('message', 'user__username')

admin.site.site_header = 'Lit Manager Administration'
admin.site.site_title = 'Lit Manager'
admin.site.index_title = 'Library Dashboard'
