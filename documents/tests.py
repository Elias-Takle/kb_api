from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Category, Document, Tag
from .serializers import DocumentSerializer


class DocumentValidationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="tester", password="pass12345"
        )
        self.context = {"request": SimpleNamespace(user=self.user)}
        self.category = Category.objects.create(name="Python")
        self.tag = Tag.objects.create(name="beginner")

    def validate(self, data, instance=None, partial=False):
        serializer = DocumentSerializer(
            instance, data=data, partial=partial, context=self.context
        )
        serializer.is_valid()
        return serializer

    def test_valid_document(self):
        s = self.validate({
            "title": "A good title", "body": "Some text",
            "category": self.category.id, "tags": [self.tag.id],
        })
        self.assertEqual(s.errors, {})

    def test_empty_title_rejected(self):
        s = self.validate({"title": "", "body": "x"})
        self.assertIn("title", s.errors)

    def test_short_title_rejected(self):
        s = self.validate({"title": "Hey", "body": "x"})
        self.assertIn("at least 5", str(s.errors["title"]))

    def test_publishing_requires_body(self):
        s = self.validate({"title": "No body here", "is_published": True})
        self.assertIn("body", s.errors)

    def test_draft_without_body_is_allowed(self):
        s = self.validate({"title": "Just a draft"})
        self.assertEqual(s.errors, {})

    def test_patch_cannot_publish_empty_document(self):
        doc = Document.objects.create(
            title="Empty one", slug="empty-one", body="", author=self.user
        )
        s = self.validate({"is_published": True}, instance=doc, partial=True)
        self.assertIn("body", s.errors)

    def test_unknown_category_rejected(self):
        s = self.validate({"title": "Bad category", "body": "x", "category": 9999})
        self.assertIn("category", s.errors)

    def test_unknown_tag_rejected(self):
        s = self.validate({"title": "Bad tag here", "body": "x", "tags": [9999]})
        self.assertIn("tags", s.errors)

    def test_duplicate_title_for_same_author_rejected(self):
        Document.objects.create(
            title="Same title", slug="same-title", body="x", author=self.user
        )
        s = self.validate({"title": "Same title", "body": "y"})
        self.assertIn("title", s.errors)

    def test_invalid_data_is_not_saved(self):
        self.validate({"title": "", "body": "x"})
        self.assertEqual(Document.objects.count(), 0)