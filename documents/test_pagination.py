from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Document


class PaginationTests(APITestCase):
    TOTAL = 105  # 10 full pages of 10, plus a last page of 5

    @classmethod
    def setUpTestData(cls):
        user = get_user_model().objects.create_user(username="tester", password="pass12345")
        Document.objects.bulk_create([
            Document(
                title=f"Document number {i:03d}",
                slug=f"document-number-{i:03d}",
                body="text",
                author=user,
                is_published=(i % 2 == 0),
            )
            for i in range(cls.TOTAL)
        ])

    def get(self, query=""):
        return self.client.get("/api/documents/" + query)

    def test_response_has_pagination_keys(self):
        response = self.get()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in ("count", "next", "previous", "results"):
            self.assertIn(key, response.data)

    def test_default_page_size_is_10(self):
        response = self.get()
        self.assertEqual(response.data["count"], self.TOTAL)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNone(response.data["previous"])
        self.assertIsNotNone(response.data["next"])

    def test_second_page(self):
        response = self.get("?page=2")
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["previous"])

    def test_last_page_is_partial_and_has_no_next(self):
        response = self.get("?page=11")
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNone(response.data["next"])

    def test_custom_page_size(self):
        response = self.get("?page=1&page_size=20")
        self.assertEqual(len(response.data["results"]), 20)

    def test_page_size_is_capped_at_100(self):
        response = self.get("?page_size=1000")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 100)

    def test_invalid_page_size_falls_back_to_default(self):
        for value in ("abc", "0", "-5"):
            response = self.get(f"?page_size={value}")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(len(response.data["results"]), 10)

    def test_nonexistent_page_returns_404(self):
        for value in ("999", "0", "abc"):
            response = self.get(f"?page={value}")
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_pages_do_not_overlap_and_cover_everything(self):
        seen = []
        url = "/api/documents/?page_size=50&ordering=title"
        while url:
            response = self.client.get(url)
            seen.extend(item["id"] for item in response.data["results"])
            url = response.data["next"]
        self.assertEqual(len(seen), self.TOTAL)
        self.assertEqual(len(seen), len(set(seen)))

    def test_count_reflects_filters(self):
        response = self.get("?is_published=true")
        self.assertEqual(response.data["count"], 53)   # even numbers 0..104
        self.assertEqual(len(response.data["results"]), 10)

    def test_next_link_keeps_other_parameters(self):
        response = self.get("?is_published=true&page_size=5")
        self.assertIn("is_published=true", response.data["next"])
        self.assertIn("page_size=5", response.data["next"])