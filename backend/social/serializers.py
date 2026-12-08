from rest_framework import serializers

from accounts.serializers import UserPublicSerializer

from .models import COMMENT_MAX_LENGTH, Comment


class CommentSerializer(serializers.ModelSerializer):
    """`Comment` in API_SPEC.md. `body` is null once the comment is deleted."""

    chapter_id = serializers.IntegerField(read_only=True)
    user = UserPublicSerializer(read_only=True)
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "chapter_id", "user", "body", "is_edited", "is_deleted", "created_at", "updated_at",
                  "can_edit", "can_delete"]
        read_only_fields = fields

    def _user(self):
        request = self.context.get("request")
        user = request.user if request else None
        return user if user and user.is_authenticated else None

    def get_can_edit(self, comment):
        user = self._user()
        return bool(user and not comment.is_deleted and comment.user_id == user.id)

    def get_can_delete(self, comment):
        user = self._user()
        return bool(user and not comment.is_deleted and (comment.user_id == user.id or user.is_admin))

    def to_representation(self, comment):
        data = super().to_representation(comment)
        if comment.is_deleted:
            data["body"] = None
        return data


class CommentCreateSerializer(serializers.Serializer):
    """`{ "body": "..." }` — plain text, 1–2000 characters after trimming."""

    body = serializers.CharField(max_length=COMMENT_MAX_LENGTH, trim_whitespace=True)
