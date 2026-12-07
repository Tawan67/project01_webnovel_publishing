from rest_framework import serializers

from .models import Chapter


class ChapterListItemSerializer(serializers.ModelSerializer):
    """`ChapterListItem` in API_SPEC.md."""

    class Meta:
        model = Chapter
        fields = ["id", "position", "title", "status", "publish_at", "published_at"]
