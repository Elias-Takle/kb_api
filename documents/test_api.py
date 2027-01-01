from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Document, Tag


class DocumentApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="tester", password="pass12345"
        )
        self.category = Category.objects.create(name="Python")
        self.tag = Tag.objects.create(name="beginner")
        self.document = Document.objects.create(
            title="Existing document", slug="existing-document",
            body="Text", author=self.user,
        )

    def login(self):
        self.client.force_authenticate(self.user)

    def test_list_is_public_and_paginated(self):
        response = self.client.get("/api/documents/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)

    def test_retrieve_one(self):
        response = self.client.get(f"/api/documents/{self.document.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Existing document")

    def test_create_requires_login(self):
        response = self.client.post(
            "/api/documents/", {"title": "Anonymous try", "body": "x"}, format="json"
        )
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_create_sets_author_and_slug(self):
        self.login()
        response = self.client.post(
            "/api/documents/",
            {"title": "Brand new document", "body": "Text",
             "category": self.category.id, "tags": [self.tag.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["author"], "tester")
        self.assertEqual(response.data["slug"], "brand-new-document")

    def test_create_invalid_returns_400_and_saves_nothing(self):
        self.login()
        before = Document.objects.count()
        response = self.client.post(
            "/api/documents/", {"title": "Hi", "body": "x"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Document.objects.count(), before)

    def test_put_replaces_document(self):
        self.login()
        response = self.client.put(
            f"/api/documents/{self.document.id}/",
            {"title": "Replaced title", "body": "New text"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.title, "Replaced title")

    def test_patch_changes_one_field(self):
        self.login()
        response = self.client.patch(
            f"/api/documents/{self.document.id}/",
            {"title": "Only the title"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.body, "Text")

    def test_delete_returns_204(self):
        self.login()
        response = self.client.delete(f"/api/documents/{self.document.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Document.objects.filter(pk=self.document.id).exists())

    def test_missing_document_returns_404(self):
        response = self.client.get("/api/documents/999999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_category_and_tag_crud(self):
        self.login()
        response = self.client.post("/api/categories/", {"name": "Security"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post("/api/tags/", {"name": "cors"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post("/api/tags/", {"name": "CORS"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)