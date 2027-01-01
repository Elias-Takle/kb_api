from django.utils.text import slugify
from rest_framework import serializers

from .models import Category, Document, Tag


class CategorySerializer(serializers.ModelSerializer):
    """Converts Category objects to JSON and back."""

    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_name(self, value):
        value = value.strip()
        duplicates = Category.objects.filter(name__iexact=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "A category with this name already exists."
            )
        return value


class TagSerializer(serializers.ModelSerializer):
    """Converts Tag objects to JSON and back."""

    class Meta:
        model = Tag
        fields = ["id", "name"]
        read_only_fields = ["id"]

    def validate_name(self, value):
        value = value.strip()
        duplicates = Tag.objects.filter(name__iexact=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "A tag with this name already exists."
            )
        return value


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
    """Converts Document objects to JSON and back, and validates input.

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

    # --- Title: empty values get a clear message ---
    title = serializers.CharField(
        max_length=200,
        error_messages={
            "required": "Title is required.",
            "blank": "Title cannot be empty.",
            "null": "Title cannot be empty.",
        },
    )

    # --- Writable relationships: the client sends ids ---
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        allow_null=True,
        required=False,
        error_messages={
            "does_not_exist": "Category with id {pk_value} does not exist.",
            "incorrect_type": "Category must be an id number.",
        },
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        required=False,
        error_messages={
            "does_not_exist": "Tag with id {pk_value} does not exist.",
            "incorrect_type": "Tags must be a list of id numbers.",
        },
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
        # Body may be empty for drafts. The object-level check below
        # requires it when is_published is true.
        extra_kwargs = {"body": {"required": False, "allow_blank": True}}
        # (author, title) duplicates are checked in validate() below.
        validators = []

    # ------------------------------------------------------------
    # Field-level validation
    # ------------------------------------------------------------
    def validate_title(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError(
                "Title must be at least 5 characters long."
            )
        return value

    # ------------------------------------------------------------
    # Object-level validation (looks at several fields together)
    # ------------------------------------------------------------
    def _get_author(self):
        """The author is the existing owner, or the logged-in user on create."""
        if self.instance is not None:
            return self.instance.author
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            return user
        return None

    def validate(self, attrs):
        instance = self.instance
        errors = {}

        # Rule: body is required when publishing.
        # On a partial update, fields that were not sent keep their old value.
        is_published = attrs.get(
            "is_published", instance.is_published if instance else False
        )
        body = attrs.get("body", instance.body if instance else "")
        if is_published and not body.strip():
            errors["body"] = "Body is required when publishing a document."

        # Rule: one author cannot reuse the same title.
        title = attrs.get("title", instance.title if instance else None)
        author = self._get_author()
        title_is_changing = instance is None or "title" in attrs
        if title and author is not None and title_is_changing:
            duplicates = Document.objects.filter(author=author, title=title)
            if instance:
                duplicates = duplicates.exclude(pk=instance.pk)
            if duplicates.exists():
                errors["title"] = "You already have a document with this title."

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        # The client never sends a slug, so we generate one from the title.
        validated_data["slug"] = generate_unique_slug(validated_data["title"])
        return super().create(validated_data)