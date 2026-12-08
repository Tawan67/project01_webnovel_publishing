import secrets

from django.conf import settings
from django.db import models

from novels.models import ModerationState


class ChapterStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    SCHEDULED = "SCHEDULED", "Scheduled"
    PUBLISHED = "PUBLISHED", "Published"


class Chapter(models.Model):
    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, related_name="chapters")
    title = models.CharField(max_length=300)
    content_html = models.TextField(blank=True)
    position = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=ChapterStatus.choices, default=ChapterStatus.DRAFT)
    publish_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    state = models.CharField(max_length=20, choices=ModerationState.choices, default=ModerationState.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["novel", "position"], name="unique_chapter_position_per_novel"),
        ]
        indexes = [models.Index(fields=["status", "publish_at"])]

    def __str__(self):
        return self.title


def chapter_image_upload_to(image, filename):
    return f"chapters/{secrets.token_hex(8)}.webp"


class ChapterImage(models.Model):
    """An image for chapter content (req_010), re-encoded to WebP. Uploaded before or while a chapter is
    edited, so it belongs to its uploader; chapters refer to it by URL in content_html."""

    uploader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chapter_images")
    image = models.ImageField(upload_to=chapter_image_upload_to)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    size_bytes = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.image.name
