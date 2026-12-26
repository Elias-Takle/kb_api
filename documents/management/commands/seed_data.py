"""Management command: python manage.py seed_data

Creates categories, tags, authors, and many documents for development.
Safe to re-run. Use --clear to delete existing documents first.
"""

import random

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from documents.models import Category, Document, Tag

CATEGORIES = [
    ("Python Programming", "Core Python language guides and techniques."),
    ("Django Development", "Building web applications with Django."),
    ("PostgreSQL", "Database design, SQL, and performance tuning."),
    ("API Development", "Designing, securing, and documenting REST APIs."),
    ("Software Engineering", "Testing, version control, and team practices."),
    ("Authentication", "Login, tokens, permissions, and password safety."),
    ("DevOps", "Deployment, environments, and automation."),
    ("Testing", "Unit tests, fixtures, and test strategy."),
]

TAGS = [
    "beginner", "advanced", "tutorial", "sql", "api", "authentication",
    "testing", "best-practices", "performance", "security", "orm", "deployment",
]

# (topic, matching category name)
TOPICS = [
    ("Python Virtual Environments", "Python Programming"),
    ("Python Decorators", "Python Programming"),
    ("Python Generators", "Python Programming"),
    ("Django Models", "Django Development"),
    ("Django Views", "Django Development"),
    ("Django Admin", "Django Development"),
    ("Django ORM", "Django Development"),
    ("PostgreSQL Indexes", "PostgreSQL"),
    ("SQL Joins", "PostgreSQL"),
    ("Database Normalization", "PostgreSQL"),
    ("REST API Design", "API Development"),
    ("API Pagination", "API Development"),
    ("Token Authentication", "Authentication"),
    ("Password Hashing", "Authentication"),
    ("Git Branching", "Software Engineering"),
    ("Code Reviews", "Software Engineering"),
    ("Docker Basics", "DevOps"),
    ("Environment Variables", "DevOps"),
    ("Unit Testing with pytest", "Testing"),
    ("Test Fixtures", "Testing"),
]

TITLE_TEMPLATES = [
    "Getting Started with {t}",
    "{t} Explained Simply",
    "{t} Best Practices",
    "Common Mistakes in {t}",
    "{t}: A Practical Guide",
    "Troubleshooting {t}",
    "Advanced {t} Techniques",
    "{t} Cheat Sheet",
]

BODY_SENTENCES = [
    "This guide walks through the core ideas step by step.",
    "Start with a small example before applying it to a real project.",
    "Always read the error message carefully; it usually points to the cause.",
    "Keep your code simple and give everything a clear name.",
    "Test your changes before you commit them.",
    "Document your decisions so teammates can follow your reasoning.",
    "Performance problems are easier to fix once you measure them.",
    "Never store secrets such as passwords or keys in your repository.",
]
DIFFICULTIES = ["beginner", "intermediate", "advanced"]

KEYWORDS = [
    "python", "django", "orm", "sql", "postgres", "api", "rest", "auth",
    "testing", "git", "docker", "performance", "security", "models",
]


class Command(BaseCommand):
    help = "Seed the database with categories, tags, authors, and documents."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count", type=int, default=1000,
            help="Number of documents to create (default 1000).",
        )
        parser.add_argument(
            "--clear", action="store_true",
            help="Delete ALL existing documents before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        count = options["count"]
        random.seed(42)  # same data every run

        if options["clear"]:
            deleted, _ = Document.objects.all().delete()
            self.stdout.write(f"Cleared {deleted} existing rows.")

        categories = self.create_categories()
        tags = self.create_tags()
        authors = self.create_authors()
        self.create_documents(count, categories, tags, authors)

        self.stdout.write(self.style.SUCCESS(
            f"Done: {Category.objects.count()} categories, "
            f"{Tag.objects.count()} tags, "
            f"{Document.objects.count()} documents."
        ))

    def create_categories(self):
        result = {}
        for name, description in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                name=name, defaults={"description": description}
            )
            result[name] = category
        return result

    def create_tags(self):
        return [Tag.objects.get_or_create(name=n)[0] for n in TAGS]

    def create_authors(self):
        User = get_user_model()
        hashed = make_password("seedpass123")  # hash once: hashing is slow
        authors = []
        for i in range(1, 6):
            user, _ = User.objects.get_or_create(
                username=f"seed_author_{i}",
                defaults={"email": f"author{i}@example.com", "password": hashed},
            )
            authors.append(user)
        return authors

    def create_documents(self, count, categories, tags, authors):
        start = Document.objects.count()
        documents = []

        for i in range(start + 1, start + count + 1):
            topic, category_name = random.choice(TOPICS)
            base_title = random.choice(TITLE_TEMPLATES).format(t=topic)
            # Number in the title keeps (author, title) unique
            title = f"{base_title} #{i}"
            slug = f"{slugify(base_title)[:36]}-{i}"
            body = " ".join(random.sample(BODY_SENTENCES, k=5))

            documents.append(Document(
                title=title,
                slug=slug,
                body=body,
                author=random.choice(authors),
                category=categories[category_name],
                is_published=random.random() < 0.7,
                views=0 if random.random() < 0.25 else random.randint(1, 5000),
                metadata={
                    "difficulty": random.choice(DIFFICULTIES),
                    "reading_minutes": random.randint(2, 20),
                },
                keywords=random.sample(KEYWORDS, k=3),
            ))

        # One INSERT for all documents instead of 1,000 separate ones
        Document.objects.bulk_create(documents, batch_size=500)

        # Attach 1 to 4 random tags to each document via the join table
        Through = Document.tags.through
        links = []
        for document in documents:
            for tag in random.sample(tags, k=random.randint(1, 4)):
                links.append(Through(document_id=document.id, tag_id=tag.id))
        Through.objects.bulk_create(links, batch_size=1000)