"""orm_practice.py : Django ORM practice queries (Week 2, Task 6).

Run from the folder that contains manage.py:
    python orm_practice.py
"""

import os

import django

# Tell Django which settings to use, then start it.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

# These imports must come AFTER django.setup()
from django.db import connection  # noqa: E402
from django.db.models import Avg, Count, F, Q  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from documents.models import Category, Document  # noqa: E402


def heading(number, text):
    print(f"\n--- {number}. {text} ---")


def preview(queryset, limit=3):
    """Print how many rows a queryset has and show the first few."""
    print("Count:", queryset.count())
    for document in queryset[:limit]:
        print("  -", document.title, "| views:", document.views)


# =====================================================
# BASIC QUERIES (1-10)
# =====================================================

# 1. Retrieve all documents
heading(1, "All documents")
all_documents = Document.objects.all()
preview(all_documents)

# 2. Only published documents
heading(2, "Published documents")
published = Document.objects.filter(is_published=True)
preview(published)

# 3. Unpublished documents
heading(3, "Unpublished documents")
unpublished = Document.objects.filter(is_published=False)
preview(unpublished)

# 4. Titles containing "Django" (icontains ignores upper/lower case)
heading(4, 'Titles containing "Django"')
django_docs = Document.objects.filter(title__icontains="Django")
preview(django_docs)

# 5. Latest 10 documents (id breaks ties between equal timestamps)
heading(5, "Latest 10 documents")
latest_ten = Document.objects.order_by("-created_at", "-id")[:10]
for document in latest_ten:
    print("  -", document.id, document.title)

# 6. More than 100 views (gt = greater than)
heading(6, "More than 100 views")
popular = Document.objects.filter(views__gt=100)
preview(popular)

# 7. Documents in a specific category
heading(7, 'Documents in category "Django Development"')
category = Category.objects.get(name="Django Development")
in_category = Document.objects.filter(category=category)
preview(in_category)
# Same result using the reverse relation (related_name="documents"):
print("Via related_name:", category.documents.count())

# 8. Zero views
heading(8, "Documents with zero views")
zero_views = Document.objects.filter(views=0)
preview(zero_views)

# 9. Count all published documents
heading(9, "Number of published documents")
print(Document.objects.filter(is_published=True).count())

# 10. Categories with more than 5 documents
heading(10, "Categories with more than 5 documents")
busy_categories = Category.objects.annotate(
    document_count=Count("documents")
).filter(document_count__gt=5)
for item in busy_categories:
    print("  -", item.name, item.document_count)


# =====================================================
# ADVANCED QUERIES (11-14)
# =====================================================

# 11. Q objects: title OR body contains a word
#     | means OR, & means AND, ~ means NOT
heading(11, 'Q object: title OR body contains "guide"')
search_term = "guide"
search_results = Document.objects.filter(
    Q(title__icontains=search_term) | Q(body__icontains=search_term)
)
preview(search_results)

# 12. F object: increase views safely
#     The +1 happens INSIDE the database, in one UPDATE statement.
heading(12, "F object: increment views")
target = Document.objects.order_by("id").first()
print("Before:", target.views)
Document.objects.filter(pk=target.pk).update(views=F("views") + 1)
target.refresh_from_db()  # reload the new value from the database
print("After: ", target.views)
# Undo it, so your seed data stays the same
Document.objects.filter(pk=target.pk).update(views=F("views") - 1)

# 13. aggregate(): one summary for the whole table
heading(13, "Aggregate: total documents and average views")
summary = Document.objects.aggregate(
    total_documents=Count("id"),
    average_views=Avg("views"),
)
print(summary)

# 14. annotate(): one number per category
heading(14, "Annotate: documents per category")
per_category = Category.objects.annotate(
    document_count=Count("documents")
).order_by("-document_count", "name")
for item in per_category:
    print("  -", item.name, item.document_count)


# =====================================================
# BONUS: QuerySets are lazy
# =====================================================
heading("Bonus", "Lazy evaluation")
with CaptureQueriesContext(connection) as captured:
    queryset = Document.objects.filter(is_published=True)
    print("After building the queryset:", len(captured), "queries")

    rows = list(queryset)  # NOW Django talks to the database
    print("After list(queryset):       ", len(captured), "query")

print("The SQL that ran:")
print(" ", str(queryset.query))