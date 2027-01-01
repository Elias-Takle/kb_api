from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "documents"

router = DefaultRouter()
router.register("documents", views.DocumentViewSet, basename="document")
router.register("categories", views.CategoryViewSet, basename="category")
router.register("tags", views.TagViewSet, basename="tag")

urlpatterns = [
    # Week 2 demo pages
    path("unoptimized/", views.document_list_unoptimized, name="unoptimized"),
    path("optimized/", views.document_list_optimized, name="optimized"),

    # Week 3 API: /api/documents/, /api/categories/, /api/tags/
    path("api/", include(router.urls)),
]