import time
from .filters import DocumentFilter
from django.db import connection
from django.shortcuts import render
from django.test.utils import CaptureQueriesContext
from rest_framework import viewsets

from .models import Category, Document, Tag
from .serializers import CategorySerializer, DocumentSerializer, TagSerializer

PAGE_SIZE = 100


# =====================================================
# Week 3: REST API ViewSets
# =====================================================

class CategoryViewSet(viewsets.ModelViewSet):
    """Create, read, update, and delete categories."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    search_fields = ["name", "description"]     
    ordering_fields = ["name", "created_at"]


class TagViewSet(viewsets.ModelViewSet):
    """Create, read, update, and delete tags."""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    search_fields = ["name"]                   
    ordering_fields = ["name"]                  



class DocumentViewSet(viewsets.ModelViewSet):
    """Create, read, update, and delete documents."""

    # Load related objects up front, so listing documents avoids the N+1 problem
    queryset = (
        Document.objects
        .select_related("author", "category")
        .prefetch_related("tags")
    )
    serializer_class = DocumentSerializer
    filterset_class = DocumentFilter
    # Search: which columns `?search=` looks in (tags__name follows the ManyToMany)
    search_fields = ["title", "body", "tags__name"]

    # Ordering: which fields the client may sort by, and the default order
    ordering_fields = ["title", "created_at", "views"]
    ordering = ["-created_at"]

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        # Tie-breaker: many documents share the same views (for example 0).
        # Adding the id keeps the order stable, so pages never repeat or skip rows.
        return queryset.order_by(*queryset.query.order_by, "pk")

    def perform_create(self, serializer):
        # The author is always the logged-in user, never taken from the JSON
        serializer.save(author=self.request.user)


# =====================================================
# Week 2: query optimization demo pages (unchanged)
# =====================================================

def get_unoptimized_documents():
    """Plain query. Related objects are NOT loaded yet."""
    return Document.objects.all()[:PAGE_SIZE]


def get_optimized_documents():
    """Same documents, but related objects are loaded up front."""
    return (
        Document.objects
        .select_related("author", "category")   # JOIN for ForeignKeys
        .prefetch_related("tags")               # 1 extra query for ManyToMany
        [:PAGE_SIZE]
    )


def build_rows(documents):
    """Read the author, category, and tags of every document."""
    rows = []
    for document in documents:
        rows.append({
            "title": document.title,
            "author": document.author.username,
            "category": document.category.name if document.category else "No category",
            "tags": [tag.name for tag in document.tags.all()],
            "views": document.views,
        })
    return rows


def measure(get_documents):
    """Run one version and return rows, query count, time, and the queries."""
    start = time.perf_counter()
    with CaptureQueriesContext(connection) as captured:
        rows = build_rows(get_documents())
    elapsed_ms = (time.perf_counter() - start) * 1000
    return rows, len(captured), elapsed_ms, captured


def _render_page(request, get_documents, title):
    rows, query_count, elapsed_ms, _ = measure(get_documents)
    context = {
        "title": title,
        "rows": rows,
        "query_count": query_count,
        "elapsed_ms": round(elapsed_ms, 1),
    }
    return render(request, "documents/document_list.html", context)


def document_list_unoptimized(request):
    """Part A: the slow version with the N+1 problem."""
    return _render_page(request, get_unoptimized_documents, "Without optimization")


def document_list_optimized(request):
    """Part B: the fast version."""
    return _render_page(request, get_optimized_documents, "With optimization")