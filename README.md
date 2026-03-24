# CampusFixIt

CampusFixIt is a Django + HTMX college issue tracking web app.

## Stack
- Django 4.2
- PostgreSQL via `django-environ`
- HTMX + Bootstrap 5
- Pillow
- crispy forms (`django-crispy-forms` + `crispy-bootstrap5`)
- Whitenoise

## Setup
1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Copy env template:
   - `copy .env.example .env` (Windows) or `cp .env.example .env` (macOS/Linux)
4. Update `.env` values (database + email + secret key).
5. Run migrations:
   - `python manage.py makemigrations`
   - `python manage.py migrate`
6. Seed sample data:
   - `python manage.py seed_data`
7. Start server:
   - `python manage.py runserver`

## Default Seed Credentials
- Admin: `admin@college.edu` / `admin123`

## Key Features
- College email-restricted registration
- Role-based access (student/admin/staff)
- Issue submission with image upload validation (max 5MB)
- HTMX upvote toggle + admin inline updates
- Status history timeline
- Notifications list + unread badge polling every 30 seconds
- Admin dashboard with filters, pagination, bulk status updates
