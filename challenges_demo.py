"""challenges_demo.py : optional challenges (JSON, array, search, constraints).

Run from the folder that contains manage.py:
    python challenges_demo.py
"""

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector  # noqa: E402
from django.db import IntegrityError, connection, transaction  # noqa: E402

from documents.models import Document  # noqa: E402


def heading(text):
    print(f"\n--- {text} ---")


# 1. JSONField ----------------------------------------------------
heading("1. JSONField: metadata")
sample = Document.objects.first()
print("Example metadata:", sample.metadata)
beginner = Document.objects.filter(metadata__difficulty="beginner")
print("Beginner documents:", beginner.count())
long_reads = Document.objects.filter(metadata__reading_minutes__gte=15)
print("Reading time 15+ minutes:", long_reads.count())

# 2. ArrayField ---------------------------------------------------
heading("2. ArrayField: keywords")
print("Example keywords:", sample.keywords)
print("Has keyword 'django':",
      Document.objects.filter(keywords__contains=["django"]).count())
print("Has 'sql' OR 'orm':",
      Document.objects.filter(keywords__overlap=["sql", "orm"]).count())

# 3. Full-text search ---------------------------------------------
heading("3. Full-text search")
VECTOR = SearchVector("title", "body", config="english")
QUERY = SearchQuery("decorators", config="english")

results = (
    Document.objects
    .annotate(search=VECTOR, rank=SearchRank(VECTOR, QUERY))
    .filter(search=QUERY)
    .order_by("-rank", "id")
)
print("Matches for 'decorators':", results.count())
for document in results[:3]:
    print("  -", document.title, "| rank:", round(document.rank, 3))

# Stemming: 'decorator' and 'decorators' are the same word to PostgreSQL
singular = Document.objects.annotate(search=VECTOR).filter(
    search=SearchQuery("decorator", config="english")
)
print("Matches for 'decorator' (singular):", singular.count())
plain = Document.objects.filter(title__icontains="decorator").count()
print("icontains 'decorator' for comparison:", plain)

# 4. GIN index ----------------------------------------------------
heading("4. GIN index: execution plan")
indexed_query = Document.objects.annotate(search=VECTOR).filter(search=QUERY)
print("Default plan:")
print(indexed_query.explain())

# With only 1,000 rows PostgreSQL prefers a Seq Scan. Forbid it to
# prove the index CAN be used. This setting affects only this connection.
with connection.cursor() as cursor:
    cursor.execute("SET enable_seqscan = off")
print("\nPlan with Seq Scan disabled:")
print(indexed_query.explain())
with connection.cursor() as cursor:
    cursor.execute("RESET enable_seqscan")

# 5. CheckConstraint ----------------------------------------------
heading("5. CheckConstraint: views cannot be negative")
try:
    with transaction.atomic():
        Document.objects.filter(pk=sample.pk).update(views=-5)
    print("ERROR: negative views were accepted!")
except IntegrityError as error:
    print("Blocked by the database:", str(error).splitlines()[0])

# 6. UniqueConstraint ---------------------------------------------
heading("6. UniqueConstraint: same author, same title")
try:
    with transaction.atomic():
        Document.objects.create(
            title=sample.title,
            slug="duplicate-title-test",
            body="This should be rejected.",
            author=sample.author,
        )
    print("ERROR: duplicate title was accepted!")
except IntegrityError as error:
    print("Blocked by the database:", str(error).splitlines()[0])

# Same title with a DIFFERENT author is allowed
other_author = (
    Document.objects.exclude(author=sample.author).first().author
)
with transaction.atomic():
    allowed = Document.objects.create(
        title=sample.title,
        slug="same-title-other-author",
        body="Different author, so this is allowed.",
        author=other_author,
    )
    print("Same title, different author: allowed (id", allowed.id, ")")
    allowed.delete()  # clean up