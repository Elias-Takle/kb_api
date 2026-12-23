import time

from django.db import connection
from django.shortcuts import render
from django.test.utils import CaptureQueriesContext

from .models import Document

PAGE_SIZE = 100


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