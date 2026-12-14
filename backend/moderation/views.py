"""Moderation endpoints: admin /admin/... (req_013, req_024; every one needs is_admin) and POST /reports/."""

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.exceptions import ReportNotOpen
from api.permissions import IsAdmin
from api.security import log_security_event
from chapters.services import banned_chapters, chapter_for_moderation, set_chapter_state
from novels.models import ModerationState
from novels.services import banned_novels, novel_for_moderation, set_novel_state, soft_delete

from .models import Ban, Report, ReportTarget
from .reports import create_report, is_reportable, target_info
from .serializers import (
    AdminUserSerializer, BanCreateSerializer, BannedContentSerializer, BanSerializer, ReportCreatedSerializer,
    ReportCreateSerializer, ReportResolveSerializer, ReportSerializer,
)
from .services import active_site_bans, create_ban, lift_ban, site_banned_user_ids


class ModerationReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")


class _StateView(APIView):
    """POST .../ban/, POST .../unban/, DELETE ... for one kind of content (novel or chapter)."""

    permission_classes = [IsAdmin]
    kind = ""  # "novel" / "chapter"
    action = None  # "ban" / "unban" / "delete"
    find = staticmethod(lambda pk: None)
    set_state = staticmethod(lambda obj, state: None)

    def _change(self, request, pk, state):
        if state == ModerationState.DELETED:
            # Also works on content its writer deleted: an admin deletion can no longer be restored (req_029).
            obj = self.find(pk, include_deleted=True)
            soft_delete(obj, request.user)
        else:
            obj = self.find(pk)
            if obj.state != state:
                self.set_state(obj, state)
        log_security_event(f"{self.kind}_{self.action}", request, **{f"{self.kind}_id": obj.pk})
        return obj

    def post(self, request, pk):
        if self.action == "ban":
            ModerationReasonSerializer(data=request.data).is_valid(raise_exception=True)
            obj = self._change(request, pk, ModerationState.BANNED)
        elif self.action == "unban":
            obj = self._change(request, pk, ModerationState.ACTIVE)
        else:
            raise Http404
        return Response({"id": obj.pk, "state": obj.state})

    def delete(self, request, pk):
        if self.action != "delete":
            raise Http404
        self._change(request, pk, ModerationState.DELETED)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminNovelBanView(_StateView):
    """POST /admin/novels/{id}/ban/"""

    kind, action = "novel", "ban"
    http_method_names = ["post", "options"]
    find = staticmethod(novel_for_moderation)
    set_state = staticmethod(set_novel_state)


class AdminNovelUnbanView(_StateView):
    """POST /admin/novels/{id}/unban/"""

    kind, action = "novel", "unban"
    http_method_names = ["post", "options"]
    find = staticmethod(novel_for_moderation)
    set_state = staticmethod(set_novel_state)


class AdminNovelDeleteView(_StateView):
    """DELETE /admin/novels/{id}/"""

    kind, action = "novel", "delete"
    http_method_names = ["delete", "options"]
    find = staticmethod(novel_for_moderation)
    set_state = staticmethod(set_novel_state)


class AdminChapterBanView(_StateView):
    """POST /admin/chapters/{id}/ban/"""

    kind, action = "chapter", "ban"
    http_method_names = ["post", "options"]
    find = staticmethod(chapter_for_moderation)
    set_state = staticmethod(set_chapter_state)


class AdminChapterUnbanView(_StateView):
    """POST /admin/chapters/{id}/unban/"""

    kind, action = "chapter", "unban"
    http_method_names = ["post", "options"]
    find = staticmethod(chapter_for_moderation)
    set_state = staticmethod(set_chapter_state)


class AdminChapterDeleteView(_StateView):
    """DELETE /admin/chapters/{id}/"""

    kind, action = "chapter", "delete"
    http_method_names = ["delete", "options"]
    find = staticmethod(chapter_for_moderation)
    set_state = staticmethod(set_chapter_state)


class BanListCreateView(generics.ListCreateAPIView):
    """GET /admin/bans/?active=&user_id=&scope= (paginated) / POST /admin/bans/."""

    permission_classes = [IsAdmin]
    serializer_class = BanSerializer

    def get_queryset(self):
        bans = Ban.objects.select_related("user", "novel", "created_by")
        params = self.request.query_params
        if params.get("active") in ("true", "false"):
            active_ids = Ban.objects.active().values("id")
            bans = bans.filter(id__in=active_ids) if params["active"] == "true" else bans.exclude(id__in=active_ids)
        if params.get("user_id", "").isdigit():
            bans = bans.filter(user_id=int(params["user_id"]))
        if params.get("scope") in ("SITE", "NOVEL"):
            bans = bans.filter(scope=params["scope"])
        return bans

    def create(self, request, *args, **kwargs):
        body = BanCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        user = get_user_model().objects.get(pk=data["user_id"])
        if user.pk == request.user.pk:
            raise serializers.ValidationError({"user_id": ["You cannot ban yourself."]})
        novel = None
        if data["novel_id"] is not None:
            try:
                novel = novel_for_moderation(data["novel_id"])
            except Http404:
                raise serializers.ValidationError({"novel_id": ["Novel not found."]}) from None
        ban = create_ban(request, user, data["scope"], novel, data["reason"], data["duration_days"])
        return Response(BanSerializer(ban).data, status=status.HTTP_201_CREATED)


class BanLiftView(APIView):
    """POST /admin/bans/{id}/lift/ — lift early; a SITE ban also unblocks the email."""

    permission_classes = [IsAdmin]

    def post(self, request, pk):
        ban = lift_ban(request, get_object_or_404(Ban.objects.select_related("user", "novel"), pk=pk))
        return Response(BanSerializer(ban).data)


class AdminUserListView(generics.ListAPIView):
    """GET /admin/users/?q=&role=READER|WRITER|ADMIN&banned=true|false (paginated, req_017)."""

    permission_classes = [IsAdmin]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        users = get_user_model().objects.order_by("-date_joined", "-id")
        params = self.request.query_params
        q = params.get("q", "").strip()
        if q:
            users = users.filter(Q(email__icontains=q) | Q(display_name__icontains=q))
        role = params.get("role")
        if role == "ADMIN":
            users = users.filter(is_admin=True)
        elif role in ("READER", "WRITER"):
            users = users.filter(active_role=role, is_admin=False)
        if params.get("banned") == "true":
            users = users.filter(id__in=site_banned_user_ids())
        elif params.get("banned") == "false":
            users = users.exclude(id__in=site_banned_user_ids())
        return users

    def get_serializer(self, *args, **kwargs):
        users = args[0] if args else []
        kwargs["context"] = {**self.get_serializer_context(), "site_bans": active_site_bans([u.id for u in users])}
        return self.serializer_class(*args, **kwargs)


class ReportCreateView(APIView):
    """POST /reports/ — a signed-in user reports a novel, chapter or comment (req_024)."""

    http_method_names = ["post", "options"]
    write_throttle_scope = "report"  # req_028 A06: 10 per hour per user

    def post(self, request):
        body = ReportCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        if not is_reportable(data["target_type"], data["target_id"]):
            raise serializers.ValidationError({"target_id": ["Not found."]})
        report = create_report(request.user, data["target_type"], data["target_id"], data["reason"])
        return Response(ReportCreatedSerializer(report).data, status=status.HTTP_201_CREATED)


class AdminReportListView(generics.ListAPIView):
    """GET /admin/reports/?status=&target_type= (paginated, newest first, req_024)."""

    permission_classes = [IsAdmin]
    serializer_class = ReportSerializer

    def get_queryset(self):
        reports = Report.objects.select_related("reporter")
        params = self.request.query_params
        if params.get("status") in ("OPEN", "RESOLVED", "DISMISSED"):
            reports = reports.filter(status=params["status"])
        if params.get("target_type") in ReportTarget.values:
            reports = reports.filter(target_type=params["target_type"])
        return reports

    def get_serializer(self, *args, **kwargs):
        reports = list(args[0]) if args else []
        kwargs["context"] = {**self.get_serializer_context(), "targets": target_info(reports)}
        return self.serializer_class(reports, *args[1:], **kwargs)


class AdminReportResolveView(APIView):
    """POST /admin/reports/{id}/resolve/ — mark RESOLVED / DISMISSED. Taking action is a separate call."""

    permission_classes = [IsAdmin]

    def post(self, request, pk):
        body = ReportResolveSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        report = get_object_or_404(Report.objects.select_related("reporter"), pk=pk)
        if not report.resolve(request.user, body.validated_data["status"]):
            raise ReportNotOpen()
        log_security_event("report_resolved", request, report_id=report.pk, status=report.status)
        return Response(ReportSerializer(report, context={"targets": target_info([report])}).data)


class AdminBannedContentView(generics.ListAPIView):
    """GET /admin/banned-content/?type=NOVEL|CHAPTER — banned items to unban (req_013 / req_024)."""

    permission_classes = [IsAdmin]
    serializer_class = BannedContentSerializer

    def get_queryset(self):
        return banned_chapters() if self.request.query_params.get("type") == "CHAPTER" else banned_novels()
