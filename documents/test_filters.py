from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Document, Tag


class DocumentFilterTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        user = get_user_model().objects.create_user(username="tester", password="pass12345")
        cls.python_cat = Category.objects.create(name="Python")
        cls.sql_cat = Category.objects.create(name="SQL")
        cls.python_tag = Tag.objects.create(name="python")
        cls.sql_tag = Tag.objects.create(name="sql")

        def make(title, category, published, views, tags):
            doc = Document.objects.create(
                title=title, slug=title.lower().replace(" ", "-"), body="text",
                author=user, category=category, is_published=published, views=views,
            )
            doc.tags.set(tags)
            return doc

        cls.d1 = make("Python basics", cls.python_cat, True, 500, [cls.python_tag])
        cls.d2 = make("Python drafts", cls.python_cat, False, 0, [cls.python_tag])
        cls.d3 = make("SQL joins", cls.sql_cat, True, 150, [cls.sql_tag])
        cls.d4 = make("Python and SQL", cls.sql_cat, True, 50, [cls.python_tag, cls.sql_tag])

    def ids(self, query):
        response = self.client.get("/api/documents/" + query)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return {item["id"] for item in response.data["results"]}

    def test_filter_by_category(self):
        self.assertEqual(self.ids(f"?category={self.python_cat.id}"), {self.d1.id, self.d2.id})

    def test_filter_published(self):
        self.assertEqual(self.ids("?is_published=true"), {self.d1.id, self.d3.id, self.d4.id})

    def test_filter_unpublished(self):
        self.assertEqual(self.ids("?is_published=false"), {self.d2.id})

    def test_filter_min_views(self):
        self.assertEqual(self.ids("?min_views=100"), {self.d1.id, self.d3.id})

    def test_filter_by_tag_name(self):
        self.assertEqual(self.ids("?tag=python"), {self.d1.id, self.d2.id, self.d4.id})

    def test_tag_filter_ignores_case_and_has_no_duplicates(self):
        response = self.client.get("/api/documents/?tag=SQL")
        self.assertEqual(response.data["count"], 2)

    def test_filters_combine(self):
        query = f"?category={self.python_cat.id}&is_published=true&min_views=100"
        self.assertEqual(self.ids(query), {self.d1.id})

    def test_unknown_category_returns_400(self):
        response = self.client.get("/api/documents/?category=99999")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_bad_min_views_returns_400(self):
        response = self.client.get("/api/documents/?min_views=abc")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)