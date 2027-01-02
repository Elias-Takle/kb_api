from rest_framework.pagination import PageNumberPagination


class StandardResultsPagination(PageNumberPagination):
    """Page-number pagination: 10 per page by default, up to 100 on request."""
    """Page-number pagination.

    Use `?page=2` to choose a page and `?page_size=20` to change how many
    results each page has (default 10, maximum 100).
    """

    page_size = 10                      # default page size
    page_size_query_param = "page_size"  # allows ?page_size=20
    max_page_size = 100                  # upper limit