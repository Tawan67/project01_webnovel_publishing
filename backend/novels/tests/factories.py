"""Plain helper functions that create novel test data (see CLAUDE.md → Testing)."""

from itertools import count

from django.utils.text import slugify

from novels.models import ContentRating, Novel, NovelStatus, NovelType, Tag

_seq = count(1)


def create_novel(writer, **fields):
    n = next(_seq)
    fields.setdefault("title", f"Novel {n}")
    fields.setdefault("type", NovelType.ORIGINAL)
    fields.setdefault("status", NovelStatus.ONGOING)
    fields.setdefault("rating", ContentRating.GENERAL)
    fields.setdefault("author_name", f"Author {n}")
    return Novel.objects.create(writer=writer, **fields)


def create_tag(name):
    return Tag.objects.create(name=name, slug=slugify(name))


def novel_payload(**overrides):
    """A valid POST /novels/ body."""
    body = {
        "title": "Dark Magic Academy",
        "synopsis": "A boy with no magic enrolls in...",
        "type": "ORIGINAL",
        "status": "ONGOING",
        "rating": "GENERAL",
        "author_name": "Mira",
    }
    body.update(overrides)
    return body
