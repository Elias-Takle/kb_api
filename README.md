# Knowledge Base / Support Docs API (Django)

Week 2 of the Backend Development Bootcamp. A Django + PostgreSQL
project built from the Week 1 database design.

## Requirements
- Python 3.10+
- PostgreSQL 14+
- Git

## Setup
1. Clone the repo:
   ```
   git clone https://github.com/YOUR-USERNAME/kb_api.git
   cd kb_api
   ```
2. Create and activate a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Mac/Linux: source .venv/bin/activate)
   ```
3. Install packages:
   ```
   pip install -r requirements.txt
   ```
4. Create the database:
   ```
   psql -U postgres -c "CREATE DATABASE kb_api;"
   ```
5. Create your env file and fill in your real values:
   ```
   copy .env.example .env        (Mac/Linux: cp .env.example .env)
   ```
6. Generate a secret key and paste it into `.env`:
   ```
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
7. Apply migrations and run the server:
   ```
   python manage.py migrate
   python manage.py runserver
   ```

## Project structure
- `config/` : project settings and main URLs
- `documents/` : the main app (models, admin, views)
- `templates/` and `static/` : shared HTML and static files

## Sections coming in later tasks
Models, migrations, admin, seeding, ORM practice, query optimization,
Debug Toolbar screenshots.