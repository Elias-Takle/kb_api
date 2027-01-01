from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Document, Tag


class SearchAndOrderingTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        user = get_user_model().objects.create_user(username="tester", password="pass12345")
        python = Tag.objects.create(name="python")
        pytest_tag = Tag.objects.create(name="pytest")
        django_orm = Tag.objects.create(name="django-orm")

        def make(title, body, views, tags, published=True):
            doc = Document.objects.create(
                title=title, slug=title.lower().replace(" ", "-"), body=body,
                author=user, views=views, is_published=published,
            )
            doc.tags.set(tags)
            return doc

        # Created in this order, so created_at ascending is d1, d2, d3, d4
        cls.d1 = make("Django models", "ORM basics", 300, [python])
        cls.d2 = make("Flask intro", "Compared with Django", 10, [], published=False)
        cls.d3 = make("SQL joins", "Joining tables", 150, [django_orm])
        cls.d4 = make("Testing guide", "Using pytest", 0, [python, pytest_tag])

    def get(self, query):
        response = self.client.get("/api/documents/" + query)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response

    def ids(self, query):
        return {item["id"] for item in self.get(query).data["results"]}

    def titles(self, query):
        return [item["title"] for item in self.get(query).data["results"]]

    # ---------------- search ----------------
    def test_search_matches_title_body_and_tag_name(self):
        # d1 = title, d2 = body, d3 = tag name "django-orm"
        self.assertEqual(self.ids("?search=django"), {self.d1.id, self.d2.id, self.d3.id})

    def test_search_is_case_insensitive(self):
        self.assertEqual(self.ids("?search=DJANGO"), self.ids("?search=django"))

    def test_search_by_tag_name_only(self):
        self.assertEqual(self.ids("?search=python"), {self.d1.id, self.d4.id})

    def test_search_does_not_return_duplicates(self):
        # d4 matches "pytest" in its body AND in its tag name
        response = self.get("?search=pytest")
        self.assertEqual(response.data["count"], 1)

    def test_search_several_words_must_all_match(self):
        self.assertEqual(self.ids("?search=django+basics"), {self.d1.id})

    def test_search_combines_with_filters(self):
        self.assertEqual(self.ids("?search=django&is_published=true"), {self.d1.id, self.d3.id})

    # ---------------- ordering ----------------
    def test_order_by_title(self):
        self.assertEqual(
            self.titles("?ordering=title"),
            ["Django models", "Flask intro", "SQL joins", "Testing guide"],
        )

    def test_order_by_views_descending(self):
        self.assertEqual(
            self.titles("?ordering=-views"),
            ["Django models", "SQL joins", "Flask intro", "Testing guide"],
        )

    def test_order_by_creation_date(self):
        ascending = [item["id"] for item in self.get("?ordering=created_at").data["results"]]
        self.assertEqual(ascending, [self.d1.id, self.d2.id, self.d3.id, self.d4.id])
        descending = [item["id"] for item in self.get("?ordering=-created_at").data["results"]]
        self.assertEqual(descending, ascending[::-1])

    def test_default_order_is_newest_first(self):
        ids = [item["id"] for item in self.get("").data["results"]]
        self.assertEqual(ids[0], self.d4.id)

    def test_disallowed_ordering_field_is_ignored(self):
        response = self.client.get("/api/documents/?ordering=author")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_ordering_is_stable_across_pages_with_tied_views(self):
        user = get_user_model().objects.get(username="tester")
        for i in range(12):
            Document.objects.create(
                title=f"Tied views {i:02d}", slug=f"tied-views-{i}", body="x",
                author=user, views=0,
            )
        page1 = self.client.get("/api/documents/?ordering=views&page_size=8&page=1")
        page2 = self.client.get("/api/documents/?ordering=views&page_size=8&page=2")
        seen = [item["id"] for item in page1.data["results"] + page2.data["results"]]
        self.assertEqual(len(seen), len(set(seen)))   # no document appears twice