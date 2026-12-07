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
