from django.core.files.base import ContentFile
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.images import crop_to_ratio, open_image, to_webp
from api.exceptions import NotOwner
from api.permissions import IsAdmin, IsOwner, IsWriter
from chapters.services import draft_and_scheduled_counts
from api.security import log_security_event

from moderation.services import check_novel_access

from .models import ModerationState, Novel, Tag
from . import services
from .serializers import (
    DeletedNovelSerializer,
    MyNovelSerializer,
    NovelDetailSerializer,
    TagCreateSerializer,
    TagSerializer,
)


def visible_novels():
    return (
        services.visible_novels()
        .select_related("writer")
        .prefetch_related("tags", "related_links")
    )


class NovelCreateView(generics.CreateAPIView):
    """POST /novels/ — Writer only (req_003)."""

    serializer_class = NovelDetailSerializer
    permission_classes = [IsWriter]

    def perform_create(self, serializer):
        serializer.save(writer=self.request.user)


class NovelDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET (public) / PATCH / DELETE (owner in Writer role) /novels/{id}/ (req_007, req_009)."""

    serializer_class = NovelDetailSerializer
    http_method_names = ["get", "patch", "delete", "options"]

    def get_queryset(self):
        return visible_novels()

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsWriter(), IsOwner()]

    def get_owner(self, novel):
        return novel.writer

    def get_object(self):
        novel = super().get_object()
        check_novel_access(self.request.user, novel)  # per-novel ban: no reading, no editing (req_013)
        return novel

    def perform_destroy(self, novel):
        # Soft delete: the row stays; the novel and its chapters become 404; restorable for 72 h (req_029).
        services.soft_delete(novel, self.request.user)
        log_security_event("novel_deleted", self.request, novel_id=novel.pk)


class NovelRestoreView(APIView):
    """POST /novels/{id}/restore/ — the owner undoes their deletion within 72 h (req_029)."""

    permission_classes = [IsWriter]

    def post(self, request, pk):
        novel = get_object_or_404(Novel, pk=pk)
        if novel.writer_id != request.user.id:
            raise NotOwner()
        check_novel_access(request.user, novel)
        services.restore(novel, request.user)
        log_security_event("novel_restored", request, novel_id=novel.pk)
        return Response(NovelDetailSerializer(visible_novels().get(pk=novel.pk), context={"request": request}).data)


COVER_MAX_BYTES = 2 * 1024 * 1024
COVER_WIDTH = 600  # stored at most 600 x 900 (2:3)


def _delete_file_after_commit(field_file):
    name, storage = field_file.name, field_file.storage
    if name:
        transaction.on_commit(lambda: storage.delete(name))


class NovelCoverView(APIView):
    """PUT / DELETE /novels/{id}/cover/ — owner uploads or removes the cover (req_011)."""

    permission_classes = [IsWriter, IsOwner]
    parser_classes = [MultiPartParser]

    def get_owner(self, novel):
        return novel.writer

    def _novel(self):
        novel = get_object_or_404(visible_novels(), pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, novel)
        check_novel_access(self.request.user, novel)
        return novel

    def put(self, request, pk):
        novel = self._novel()
        image = open_image(request.FILES.get("file"), COVER_MAX_BYTES)
        webp = to_webp(crop_to_ratio(image, 2, 3, COVER_WIDTH))
        with transaction.atomic():
            _delete_file_after_commit(novel.cover)
            novel.cover.save("cover.webp", ContentFile(webp), save=False)
            novel.save(update_fields=["cover", "updated_at"])
        return Response({"cover_url": novel.cover_url})

    def delete(self, request, pk):
        novel = self._novel()
        with transaction.atomic():
            _delete_file_after_commit(novel.cover)
            novel.cover = ""
            novel.save(update_fields=["cover", "updated_at"])
        return Response({"cover_url": novel.cover_url})


class MyNovelListView(generics.ListAPIView):
    """GET /me/novels/ — the writer dashboard's novel list (req_017)."""

    serializer_class = MyNovelSerializer
    permission_classes = [IsWriter]

    def _deleted(self):
        return self.request.query_params.get("deleted") == "true"

    def get_queryset(self):
        mine = Novel.objects.filter(writer=self.request.user).select_related("writer").prefetch_related("tags")
        if self._deleted():  # "Recently deleted": still restorable (req_029)
            return services.restorable(mine, self.request.user).order_by("-deleted_at", "-id")
        return mine.exclude(state=ModerationState.DELETED).order_by("-updated_at", "-id")

    def get_serializer(self, page, **kwargs):
        context = {**self.get_serializer_context(), "counts": draft_and_scheduled_counts([n.id for n in page])}
        serializer_class = DeletedNovelSerializer if self._deleted() else self.serializer_class
        return serializer_class(page, context=context, **kwargs)


class TagListView(generics.ListAPIView):
    """GET /tags/ — the admin-managed tag list, by name (req_020). Not paginated."""

    permission_classes = [AllowAny]
    serializer_class = TagSerializer
    pagination_class = None
    queryset = Tag.objects.order_by("name")


class AdminTagCreateView(generics.CreateAPIView):
    """POST /admin/tags/ (req_017, req_020)."""

    permission_classes = [IsAdmin]
    serializer_class = TagCreateSerializer

    def perform_create(self, serializer):
        tag = serializer.save()
        log_security_event("tag_created", self.request, tag_id=tag.pk)


class AdminTagDeleteView(generics.DestroyAPIView):
    """DELETE /admin/tags/{id}/ — also removes the tag from every novel (req_020)."""

    permission_classes = [IsAdmin]
    queryset = Tag.objects.all()

    def perform_destroy(self, tag):
        log_security_event("tag_deleted", self.request, tag_id=tag.pk)
        tag.delete()  # the novel ↔ tag rows go with it
