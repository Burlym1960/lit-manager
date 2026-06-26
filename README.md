# Lit Manager — Library Management System

A Django web application for managing a small library's book catalog and borrowing system. Built with class-based views, SQLite, Bootstrap 5, and a modern responsive UI.

## Setup Instructions

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd lit-manager

# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Apply database migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# (Optional) Load sample books and members
python manage.py seed_library

# Run development server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

### Running Tests

```bash
python manage.py test books
```

---

## Application Overview

### Project: `config`
Django project configuration — settings, root URLs, WSGI/ASGI.

### App: `books`
The main application handling all library logic: catalog, members, borrowing, search, and dashboard.

---

## Models

### `Book`
Represents a title in the library catalog.

| Field | Type | Description |
|-------|------|-------------|
| `title` | CharField | Book title |
| `author` | CharField | Author name |
| `isbn` | CharField | Unique 13-digit ISBN |
| `genre` | CharField | Category (Fiction, Mystery, etc.) |
| `total_copies` | PositiveIntegerField | Total owned copies |
| `available_copies` | PositiveIntegerField | Copies currently on shelf |
| `description` | TextField | Optional summary |
| `cover_image` | ImageField | Optional uploaded cover |
| `date_joined` | — | *(on Member model)* |

**Methods:** `can_borrow()` — returns `True` if `available_copies > 0`.

### `Member`
A registered library patron.

| Field | Type | Description |
|-------|------|-------------|
| `name` | CharField | Full name |
| `email` | EmailField | Unique contact email |
| `membership_number` | CharField | Unique member ID |
| `date_joined` | DateField | Registration date (auto) |

### `BorrowRecord`
Links a `Member` to a `Book` for a loan period.

| Field | Type | Description |
|-------|------|-------------|
| `member` | ForeignKey → Member | Who borrowed |
| `book` | ForeignKey → Book | Which book |
| `borrow_date` | DateField | Date checked out (auto) |
| `due_date` | DateField | Return deadline |
| `return_date` | DateField (nullable) | Date returned; `null` = still on loan |

**Methods:** `is_overdue()` — `True` if not returned and past due date.

---

## Views & URLs (Class-Based Views)

All URLs use the `books` app namespace (`books:book_list`, etc.).

| View | URL | Description |
|------|-----|-------------|
| `LandingView` | `/` | Public homepage with search and book showcase |
| `DashboardView` | `/dashboard/` | Stats: total books, members, overdue borrows *(login required)* |
| `BookListView` | `/books/` | Paginated book catalog with search/filter |
| `BookDetailView` | `/books/<id>/` | Single book details |
| `MemberListView` | `/members/` | Paginated member list |
| `MemberDetailView` | `/members/<id>/` | Member profile and borrow history |
| `BorrowBookView` | `/books/<id>/borrow/` | Borrow form; decrements `available_copies` *(login required)* |
| `ReturnBookView` | `/borrows/<id>/return/` | Return form; increments `available_copies` *(login required)* |
| `SearchView` | `/search/?q=` | Search by title, author, genre, or ISBN |

---

## Templates

- **`base.html`** — Base layout with navbar, search bar, footer, and `{% block %}` inheritance
- **`dashboard.html`** — Total books, total members, overdue borrows, recent activity
- **`book_search.html`** — Filtered results via `?q=` query parameter
- **`landing.html`** — Homepage with hero, searchable catalog, and book cover showcase
- Partials: `book_card.html`, `book_cover.html`, `pagination.html`

---

## Django Admin

All three models are registered with custom configuration:

- **`list_display`** — Key fields visible in list view (e.g. title, author, copies for books)
- **`search_fields`** — Searchable columns per model (title/author/ISBN for books, name/email for members)
- **`list_filter`** — Filter by genre, dates, return status

Access at **http://127.0.0.1:8000/admin/**

---

## Stretch Goals Implemented

- ✅ Pagination on book list (`paginate_by = 12`)
- ✅ `@login_required` on borrow and return views
- ✅ Unit tests: model method, view status code, form validation, borrow workflow

---

## Project Structure

```
lit-manager/
├── books/              # Library app (models, views, forms, admin, tests)
├── config/             # Django project settings
├── templates/          # HTML templates
├── static/             # CSS and JavaScript
├── media/              # Uploaded cover images
├── requirements.txt    # Python dependencies (pip freeze)
├── manage.py
└── README.md
```

## License

Educational project — Lit Manager.
