from rest_framework import serializers
from django.utils.text import slugify

from .models import Category, Document, Tag


class CategorySerializer(serializers.ModelSerializer):
    """Converts Category objects to JSON and back."""

    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at"]
        read_only_fields = ["id", "created_at"]


class TagSerializer(serializers.ModelSerializer):
    """Converts Tag objects to JSON and back."""

    class Meta:
        model = Tag
        fields = ["id", "name"]
        read_only_fields = ["id"]


def generate_unique_slug(title):
    """Build a URL-friendly slug from the title that no other document uses."""
    base = slugify(title)[:40] or "document"
    slug = base
    number = 2
    while Document.objects.filter(slug=slug).exists():
        suffix = f"-{number}"
        slug = f"{base[:50 - len(suffix)]}{suffix}"  # SlugField max is 50
        number += 1
    return slug


class DocumentSerializer(serializers.ModelSerializer):
    """Converts Document objects to JSON and back.

    Writing:  send `category` (an id) and `tags` (a list of ids).
    Reading:  you also get `author`, `category_name`, and `tag_names`.
    """

    # --- Read-only helpers (shown in responses, ignored in requests) ---
    author = serializers.CharField(source="author.username", read_only=True)
    category_name = serializers.CharField(
        source="category.name", read_only=True, allow_null=True
    )
    tag_names = serializers.SlugRelatedField(
        source="tags", many=True, read_only=True, slug_field="name"
    )

    # --- Writable relationships: the client sends ids ---
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), allow_null=True, required=False
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, required=False
    )

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "slug",
            "body",
            "author",
            "category",
            "category_name",
            "tags",
            "tag_names",
            "is_published",
            "views",
            "metadata",
            "keywords",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "views", "created_at", "updated_at"]
        # We check (author, title) duplicates ourselves in Task 3,
        # because the author comes from the logged-in user, not from the JSON.
        validators = []

    def create(self, validated_data):
        # The client never sends a slug, so we generate one from the title.
        validated_data["slug"] = generate_unique_slug(validated_data["title"])
        return super().create(validated_data)