import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.core.validators import URLValidator
from django.db import models

from .search import tokenize

PLACEHOLDER_COVER_URL = "/static/placeholder-cover.webp"
TAG_COOLDOWN = timedelta(days=7)


def cover_upload_to(novel, filename):
    # A new name per upload, so browsers never show an old cached cover after a change (req_011).
    return f"covers/{novel.pk}-{secrets.token_hex(4)}.webp"


class NovelType(models.TextChoices):
    ORIGINAL = "ORIGINAL", "Original"
    TRANSLATED = "TRANSLATED", "Translated"


class NovelStatus(models.TextChoices):
    ONGOING = "ONGOING", "Ongoing"
    COMPLETED = "COMPLETED", "Completed"


class ContentRating(models.TextChoices):
    GENERAL = "GENERAL", "General"
    ADULT_18 = "ADULT_18", "18+"


RESTORE_WINDOW = timedelta(hours=72)  # req_029: deleted novels / chapters can be restored for 3 days


class ModerationState(models.TextChoices):
    """Shared by Novel and Chapter. Anything not ACTIVE is hidden (404)."""

    ACTIVE = "ACTIVE", "Active"
    BANNED = "BANNED", "Banned"
    DELETED = "DELETED", "Deleted"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Novel(models.Model):
    writer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="novels")
    title = models.CharField(max_length=200)
    # Words of the title for search (req_015), set by save() whenever the title is saved.
    title_tokens = ArrayField(models.CharField(max_length=200), default=list, blank=True, editable=False)
    synopsis = models.TextField(blank=True)
    type = models.CharField(max_length=20, choices=NovelType.choices)
    status = models.CharField(max_length=20, choices=NovelStatus.choices)
    rating = models.CharField(max_length=20, choices=ContentRating.choices)
    author_name = models.CharField(max_length=200)
    illustrator = models.CharField(max_length=200, blank=True)
    cover = models.ImageField(upload_to=cover_upload_to, blank=True)  # WebP, 2:3 (req_011)
    # Translated novels only (null when type = ORIGINAL)
    original_title = models.CharField(max_length=300, null=True, blank=True)
    original_language = models.CharField(max_length=100, null=True, blank=True)
    translator = models.CharField(max_length=200, null=True, blank=True)
    state = models.CharField(max_length=20, choices=ModerationState.choices, default=ModerationState.ACTIVE)
    # Set when state becomes DELETED; the owner can restore within RESTORE_WINDOW (req_029).
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    tags = models.ManyToManyField(Tag, blank=True, related_name="novels")
    tags_changed_at = models.DateTimeField(null=True, blank=True)
    last_published_at = models.DateTimeField(null=True, blank=True)
    total_reads = models.PositiveIntegerField(default=0)
    total_likes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["state", "last_published_at"]),
            GinIndex(fields=["title_tokens"], name="novel_title_tokens_gin"),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is None or "title" in update_fields:
            self.title_tokens = tokenize(self.title)
            if update_fields is not None:
                kwargs["update_fields"] = {*update_fields, "title_tokens"}
        super().save(*args, **kwargs)

    @property
    def cover_url(self):
        return self.cover.url if self.cover else PLACEHOLDER_COVER_URL

    def is_visible_to(self, user):
        # Bans (req_013) are added in Phase 3.
        return self.state == ModerationState.ACTIVE

    def next_tag_change_at(self):
        return self.tags_changed_at + TAG_COOLDOWN if self.tags_changed_at else None


class RelatedLink(models.Model):
    novel = models.ForeignKey(Novel, on_delete=models.CASCADE, related_name="related_links")
    label = models.CharField(max_length=100)
    url = models.URLField(max_length=500, validators=[URLValidator(schemes=["http", "https"])])

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.label
