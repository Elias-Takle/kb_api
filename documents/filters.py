from django_filters import rest_framework as filters

from .models import Document


class DocumentFilter(filters.FilterSet):
    """Filters for /api/documents/

    ?category=1          documents in that category (by id)
    ?is_published=true   published (true) or unpublished (false)
    ?min_views=100       documents with at least 100 views
    ?tag=python          documents that have a tag with this name
    """

    min_views = filters.NumberFilter(
        field_name="views", lookup_expr="gte", min_value=0,
        help_text="Only documents with at least this many views.",
    )
    tag = filters.CharFilter(
        field_name="tags__name", lookup_expr="iexact", distinct=True,
        help_text="Only documents that have a tag with this name.",
    )

    class Meta:
        model = Document
        fields = ["category", "is_published", "min_views", "tag"]