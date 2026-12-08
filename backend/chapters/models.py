import secrets

from django.conf import settings
from django.db import models

from novels.models import ModerationState


class ChapterStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    SCHEDULED = "SCHEDULED", "Scheduled"
    PUBLISHED = "PUBLISHED", "Published"


class BatchStatus(models.TextChoices):
    PREVIEW = "PREVIEW", "Preview"
    CONFIRMED = "CONFIRMED", "Confirmed"
    CANCELLED = "CANCELLED", "Cancelled"


class SortMode(models.TextChoices):
    UPLOAD_ORDER = "UPLOAD_ORDER", "Upload order"
    ALPHABETICAL = "ALPHABETICAL", "Alphabetical"
    MANUAL = "MANUAL", "Manual"


class ScheduleMode(models.TextChoices):
    NOW = "NOW", "Now"
    SAME_TIME = "SAME_TIME", "Same time"  # Phase 5 (req_022)
    FIXED_INTERVAL = "FIXED_INTERVAL", "Fixed interval"  # Phase 5 (req_022)


class UploadBatch(models.Model):
    """Mode 2 multi-file upload (req_005). Its chapters stay DRAFT until the batch is confirmed."""

    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, related_name="upload_batches")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="upload_batches")
    status = models.CharField(max_length=20, choices=BatchStatus.choices, default=BatchStatus.PREVIEW)
    sort_mode = models.CharField(max_length=20, choices=SortMode.choices, default=SortMode.UPLOAD_ORDER)
    schedule_mode = models.CharField(max_length=20, choices=ScheduleMode.choices, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Batch {self.pk} ({self.status})"


class Chapter(models.Model):
    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, related_name="chapters")
    title = models.CharField(max_length=300)
    content_html = models.TextField(blank=True)
    position = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=ChapterStatus.choices, default=ChapterStatus.DRAFT)
    publish_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    state = models.CharField(max_length=20, choices=ModerationState.choices, default=ModerationState.ACTIVE)
    # Set when state becomes DELETED; the owner can restore within RESTORE_WINDOW (req_029).
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    # Mode 2 only (req_005): the batch, the uploaded file and its place in the upload.
    batch = models.ForeignKey(UploadBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name="chapters")
    file_name = models.CharField(max_length=255, blank=True)
    upload_order = models.PositiveIntegerField(null=True, blank=True)
    reviewed = models.BooleanField(default=False)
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
