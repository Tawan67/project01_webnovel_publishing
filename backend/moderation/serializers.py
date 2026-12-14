from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.serializers import UserPublicSerializer

from .models import Ban, BanScope, Report, ReportStatus, ReportTarget

MAX_BAN_DAYS = 36500  # ~100 years; use null for permanent


class BanNovelSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()


class BanSerializer(serializers.ModelSerializer):
    """`Ban` object in API_SPEC.md (admin only, so it includes the user's email)."""

    user = UserPublicSerializer(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    novel = BanNovelSerializer(read_only=True, allow_null=True)
    created_by = UserPublicSerializer(read_only=True, allow_null=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Ban
        fields = ["id", "user", "user_email", "scope", "novel", "reason", "created_by", "created_at",
                  "expires_at", "lifted_at", "is_active"]
        read_only_fields = fields

    def get_is_active(self, ban):
        return ban.is_active()


class BanCreateSerializer(serializers.Serializer):
    """POST /admin/bans/ body. The view turns the ids into objects."""

    user_id = serializers.IntegerField()
    scope = serializers.ChoiceField(choices=BanScope.choices)
    novel_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")
    duration_days = serializers.IntegerField(min_value=1, max_value=MAX_BAN_DAYS, allow_null=True)

    def validate_user_id(self, user_id):
        user = get_user_model().objects.filter(pk=user_id).first()
        if user is None:
            raise serializers.ValidationError("User not found.")
        if user.is_admin:
            raise serializers.ValidationError("Admins cannot be banned.")
        return user_id

    def validate(self, data):
        if data["scope"] == BanScope.NOVEL and data["novel_id"] is None:
            raise serializers.ValidationError({"novel_id": ["Required when scope is NOVEL."]})
        if data["scope"] == BanScope.SITE and data["novel_id"] is not None:
            raise serializers.ValidationError({"novel_id": ["Must be null when scope is SITE."]})
        return data


class ActiveBanSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    reason = serializers.CharField()
    expires_at = serializers.DateTimeField(allow_null=True)


class AdminUserSerializer(serializers.ModelSerializer):
    """A row of GET /admin/users/ (req_017): includes the email, so admin only."""

    active_site_ban = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()
        fields = ["id", "email", "display_name", "active_role", "is_admin", "date_joined", "active_site_ban"]
        read_only_fields = fields

    def get_active_site_ban(self, user):
        ban = self.context["site_bans"].get(user.id)
        return ActiveBanSerializer(ban).data if ban else None


class ReportCreateSerializer(serializers.Serializer):
    """POST /reports/ body (req_024). Whether the target exists is checked by the view."""

    target_type = serializers.ChoiceField(choices=ReportTarget.choices)
    target_id = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=500, trim_whitespace=True)


class ReportCreatedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ["id", "status", "created_at"]
        read_only_fields = fields


class ReportLinkSerializer(serializers.Serializer):
    novel_id = serializers.IntegerField(allow_null=True)
    chapter_id = serializers.IntegerField(allow_null=True)


class ReportSerializer(serializers.ModelSerializer):
    """Report object of GET /admin/reports/. `context["targets"]` comes from reports.target_info()."""

    reporter = UserPublicSerializer(read_only=True)
    target_preview = serializers.SerializerMethodField()
    target_state = serializers.SerializerMethodField()
    target_link = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = ["id", "reporter", "target_type", "target_id", "target_preview", "target_state", "target_link",
                  "reason", "status", "created_at", "resolved_at"]
        read_only_fields = fields

    def _target(self, report):
        return self.context["targets"][(report.target_type, report.target_id)]

    def get_target_preview(self, report):
        return self._target(report)["preview"]

    def get_target_state(self, report):
        return self._target(report)["state"]

    def get_target_link(self, report):
        return ReportLinkSerializer(self._target(report)["link"]).data


class ReportResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[ReportStatus.RESOLVED, ReportStatus.DISMISSED])


class BannedContentSerializer(serializers.Serializer):
    """A row of GET /admin/banned-content/: a banned novel or chapter."""

    type = serializers.SerializerMethodField()
    id = serializers.IntegerField()
    title = serializers.CharField()
    novel = serializers.SerializerMethodField()
    writer = serializers.SerializerMethodField()
    updated_at = serializers.DateTimeField()

    def _is_chapter(self, obj):
        return hasattr(obj, "novel_id")

    def get_type(self, obj):
        return ReportTarget.CHAPTER if self._is_chapter(obj) else ReportTarget.NOVEL

    def get_novel(self, obj):
        return BanNovelSerializer(obj.novel).data if self._is_chapter(obj) else None

    def get_writer(self, obj):
        writer = obj.novel.writer if self._is_chapter(obj) else obj.writer
        return UserPublicSerializer(writer).data
