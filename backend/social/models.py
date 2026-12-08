from django.conf import settings
from django.db import models

COMMENT_MAX_LENGTH = 2000


class Like(models.Model):
    """One like per user per novel (req_012). `Novel.total_likes` is the cached count."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes")
    novel = models.ForeignKey("novels.Novel", on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "novel"], name="unique_like_per_user_novel")]
        indexes = [models.Index(fields=["created_at"])]  # 30-day window for Recommended (req_008)

    def __str__(self):
        return f"{self.user_id} likes {self.novel_id}"


class Comment(models.Model):
    """Plain-text comment on a chapter (req_012). Soft-deleted so admins can still review it (req_018)."""

    chapter = models.ForeignKey("chapters.Chapter", on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    body = models.TextField(max_length=COMMENT_MAX_LENGTH)
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["chapter", "created_at"])]

    def __str__(self):
        return f"Comment {self.pk} on chapter {self.chapter_id}"

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=["is_deleted", "updated_at"])
