"""Admin moderation endpoints under /admin/ (req_013). Every view needs is_admin."""

from django.contrib.auth import get_user_model
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsAdmin
from api.security import log_security_event
from chapters.services import chapter_for_moderation, set_chapter_state
from novels.models import ModerationState
from novels.services import novel_for_moderation, set_novel_state, soft_delete

from .models import Ban
from .serializers import BanCreateSerializer, BanSerializer
from .services import create_ban, lift_ban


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
