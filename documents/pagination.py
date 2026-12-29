from rest_framework.pagination import PageNumberPagination


class StandardResultsPagination(PageNumberPagination):
    """Page-number pagination: 10 per page by default, up to 100 on request."""

    page_size = 10                      # default page size
    page_size_query_param = "page_size"  # allows ?page_size=20
    max_page_size = 100                  # upper limit