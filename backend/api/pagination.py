from urllib.parse import urlsplit, urlunsplit

from rest_framework.pagination import PageNumberPagination


def _relative(url):
    """Drop scheme and host: behind nginx the absolute URL would have the wrong host/port."""
    if url is None:
        return None
    parts = urlsplit(url)
    return urlunsplit(("", "", parts.path, parts.query, ""))


class StandardPagination(PageNumberPagination):
    """`?page=1&page_size=20`, max 50 (API_SPEC.md → Pagination)."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50

    def get_next_link(self):
        return _relative(super().get_next_link())

    def get_previous_link(self):
        return _relative(super().get_previous_link())
