"""Plain helper functions that create chapter test data (see CLAUDE.md → Testing)."""

from django.utils import timezone

from chapters.models import Chapter, ChapterStatus


def create_chapter(novel, position, status=ChapterStatus.PUBLISHED, **fields):
    fields.setdefault("title", f"Chapter {position}")
    fields.setdefault("content_html", f"<p>Content of chapter {position}</p>")
    if status == ChapterStatus.PUBLISHED:
        fields.setdefault("published_at", timezone.now())
    return Chapter.objects.create(novel=novel, position=position, status=status, **fields)
