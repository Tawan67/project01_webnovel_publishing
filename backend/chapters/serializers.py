from rest_framework import serializers

from .models import Chapter, ChapterStatus
from .sanitize import CONTENT_MAX_LENGTH, sanitize_chapter_html
from .services import neighbours

SCHEDULE_MODES = ["NOW", "SCHEDULE", "DRAFT"]
PHASE_1_MODES = {"NOW"}


class ChapterListItemSerializer(serializers.ModelSerializer):
    """`ChapterListItem` in API_SPEC.md."""

    class Meta:
        model = Chapter
        fields = ["id", "position", "title", "status", "publish_at", "published_at"]


class ScheduleSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=SCHEDULE_MODES)

    def validate_mode(self, mode):
        if mode not in PHASE_1_MODES:
            # Scheduling (req_022) and drafts (req_023) arrive in Phase 5.
            raise serializers.ValidationError("Only NOW is available for now.")
        return mode


class ChapterContentSerializer(serializers.Serializer):
    """title + content_html, sanitised. Used by preview, create and edit."""

    title = serializers.CharField(max_length=300)
    content_html = serializers.CharField(max_length=CONTENT_MAX_LENGTH)

    def validate_content_html(self, value):
        clean = sanitize_chapter_html(value)
        if not clean:
            raise serializers.ValidationError("Content is empty after removing unsupported HTML.")
        return clean


class ChapterCreateSerializer(ChapterContentSerializer):
    schedule = ScheduleSerializer(required=False)


class ChapterUpdateSerializer(ChapterContentSerializer):
    title = serializers.CharField(max_length=300, required=False)
    content_html = serializers.CharField(max_length=CONTENT_MAX_LENGTH, required=False)
    schedule = ScheduleSerializer(required=False)

    def validate(self, attrs):
        if "schedule" in attrs and self.instance.status == ChapterStatus.PUBLISHED:
            raise serializers.ValidationError({"schedule": ["Only allowed while the chapter is DRAFT or SCHEDULED."]})
        return attrs


class ChapterNavSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "title"]


class ChapterDetailSerializer(serializers.ModelSerializer):
    """`ChapterDetail` in API_SPEC.md."""

    novel = serializers.SerializerMethodField()
    previous = serializers.SerializerMethodField()
    next = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Chapter
        fields = ["id", "novel", "position", "title", "content_html", "status", "publish_at", "published_at",
                  "previous", "next", "is_owner"]

    def _neighbours(self, chapter):
        if not hasattr(self, "_nav"):
            self._nav = neighbours(chapter)
        return self._nav

    def get_novel(self, chapter):
        return {"id": chapter.novel.id, "title": chapter.novel.title, "rating": chapter.novel.rating}

    def get_previous(self, chapter):
        previous = self._neighbours(chapter)[0]
        return ChapterNavSerializer(previous).data if previous else None

    def get_next(self, chapter):
        next_ = self._neighbours(chapter)[1]
        return ChapterNavSerializer(next_).data if next_ else None

    def get_is_owner(self, chapter):
        request = self.context.get("request")
        user = request.user if request else None
        return bool(user and user.is_authenticated and chapter.novel.writer_id == user.id)
