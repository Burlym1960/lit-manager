from datetime import date, timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import Book, BorrowRecord, Category, Member

User = get_user_model()

FORM_CONTROL = 'form-control'
FORM_SELECT = 'form-select'


class BookSearchForm(forms.Form):
    query = forms.CharField(
        max_length=255, required=False,
        widget=forms.TextInput(attrs={
            'class': f'{FORM_CONTROL} form-control-lg',
            'placeholder': 'Search by title, author, ISBN, or category...',
            'autocomplete': 'off',
        }),
    )
    genre = forms.ChoiceField(
        required=False,
        choices=[('', 'All Categories')] + list(Book.GENRE_CHOICES),
        widget=forms.Select(attrs={'class': FORM_SELECT}),
    )


class BorrowForm(forms.ModelForm):
    due_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date', 'class': FORM_CONTROL,
            'min': (date.today() + timedelta(days=1)).isoformat(),
        }),
        help_text='Default loan period is 14 days.',
    )

    class Meta:
        model = BorrowRecord
        fields = ['member', 'due_date']
        widgets = {'member': forms.Select(attrs={'class': FORM_SELECT})}

    def __init__(self, *args, book=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.book = book
        self.fields['member'].queryset = Member.objects.filter(is_active=True).order_by('name')
        if not self.initial.get('due_date'):
            self.fields['due_date'].initial = (date.today() + timedelta(days=14)).isoformat()

    def clean(self):
        cleaned = super().clean()
        if self.book and not self.book.can_borrow():
            raise ValidationError('This book has no available copies.')
        due = cleaned.get('due_date')
        if due and due <= date.today():
            raise ValidationError('Due date must be in the future.')
        member = cleaned.get('member')
        if member and self.book:
            if BorrowRecord.objects.filter(
                member=member, book=self.book, return_date__isnull=True,
            ).exists():
                raise ValidationError(f'{member.name} already has this book on loan.')
        return cleaned


class IssueBookForm(forms.ModelForm):
    """Staff form to issue a book with custom dates."""

    class Meta:
        model = BorrowRecord
        fields = ['member', 'book', 'borrow_date', 'due_date']
        widgets = {
            'member': forms.Select(attrs={'class': FORM_SELECT}),
            'book': forms.Select(attrs={'class': FORM_SELECT}),
            'borrow_date': forms.DateInput(attrs={'type': 'date', 'class': FORM_CONTROL}),
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': FORM_CONTROL}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['member'].queryset = Member.objects.filter(is_active=True).order_by('name')
        self.fields['book'].queryset = Book.objects.filter(available_copies__gt=0).order_by('title')
        self.fields['borrow_date'].initial = date.today()
        self.fields['due_date'].initial = date.today() + timedelta(days=14)

    def clean(self):
        cleaned = super().clean()
        book = cleaned.get('book')
        if book and not book.can_borrow():
            raise ValidationError(f'"{book.title}" has no available copies.')
        borrow_date = cleaned.get('borrow_date')
        due_date = cleaned.get('due_date')
        if borrow_date and due_date and due_date <= borrow_date:
            raise ValidationError('Due date must be after borrow date.')
        return cleaned


class ReturnBookForm(forms.Form):
    return_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date', 'class': FORM_CONTROL,
            'max': date.today().isoformat(),
        }),
        initial=date.today,
    )

    def clean_return_date(self):
        rd = self.cleaned_data.get('return_date')
        if rd and rd > date.today():
            raise ValidationError('Return date cannot be in the future.')
        return rd


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            'title', 'author', 'isbn', 'genre', 'category', 'description',
            'cover_image', 'total_copies', 'available_copies', 'average_rating',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': FORM_CONTROL, 'placeholder': 'Book title'}),
            'author': forms.TextInput(attrs={'class': FORM_CONTROL, 'placeholder': 'Author'}),
            'isbn': forms.TextInput(attrs={'class': FORM_CONTROL, 'placeholder': 'ISBN'}),
            'genre': forms.Select(attrs={'class': FORM_SELECT}),
            'category': forms.Select(attrs={'class': FORM_SELECT}),
            'description': forms.Textarea(attrs={'class': FORM_CONTROL, 'rows': 4}),
            'cover_image': forms.FileInput(attrs={'class': FORM_CONTROL, 'accept': 'image/*'}),
            'total_copies': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 1}),
            'available_copies': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 0}),
            'average_rating': forms.NumberInput(attrs={'class': FORM_CONTROL, 'min': 0, 'max': 5, 'step': 0.1}),
        }

    def clean(self):
        cleaned = super().clean()
        total = cleaned.get('total_copies')
        avail = cleaned.get('available_copies')
        if total and avail and avail > total:
            raise ValidationError('Available copies cannot exceed total copies.')
        return cleaned


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['name', 'email', 'phone_number', 'membership_number', 'profile_picture', 'role', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'email': forms.EmailInput(attrs={'class': FORM_CONTROL}),
            'phone_number': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'membership_number': forms.TextInput(attrs={'class': FORM_CONTROL}),
            'profile_picture': forms.FileInput(attrs={'class': FORM_CONTROL, 'accept': 'image/*'}),
            'role': forms.Select(attrs={'class': FORM_SELECT}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class MemberUserCreateForm(UserCreationForm):
    """Create Django user + linked member profile."""

    full_name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': FORM_CONTROL}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': FORM_CONTROL}))
    phone_number = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': FORM_CONTROL}))
    role = forms.ChoiceField(choices=Member.ROLE_CHOICES, widget=forms.Select(attrs={'class': FORM_SELECT}))
    membership_number = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': FORM_CONTROL}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs['class'] = FORM_CONTROL
        self.fields['password2'].widget.attrs['class'] = FORM_CONTROL

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['full_name']
        if commit:
            user.save()
            Member.objects.create(
                user=user,
                name=self.cleaned_data['full_name'],
                email=self.cleaned_data['email'],
                phone_number=self.cleaned_data.get('phone_number', ''),
                membership_number=self.cleaned_data['membership_number'],
                role=self.cleaned_data['role'],
            )
        return user


class AIRecommendForm(forms.Form):
    query = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': FORM_CONTROL,
            'placeholder': 'Suggest books about entrepreneurship...',
        }),
    )
