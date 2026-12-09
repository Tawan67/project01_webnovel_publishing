from django.core.files.base import ContentFile
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.exceptions import NotOwner
from api.images import open_image, to_webp
from api.security import log_security_event
from api.permissions import IsOwner, IsWriter
from novels.models import ModerationState, Novel
from moderation.services import check_novel_access, site_banned_user_ids
from novels.services import mark_published, restorable, restore, soft_delete, visible_novels
from stats.services import read_chapter_ids, record_chapter_read

from .models import Chapter, ChapterImage, ChapterStatus
from .serializers import (
    ChapterContentSerializer,
    ChapterCreateSerializer,
    ChapterDetailSerializer,
    ChapterListItemSerializer,
    ChapterUpdateSerializer,
    DeletedChapterSerializer,
)
from .services import all_active_chapters, next_position, published_chapters


def _is_owner(user, novel):
    return user.is_authenticated and novel.writer_id == user.id


class ChapterPreviewView(APIView):
    """POST /chapters/preview/ — sanitised preview, nothing saved (req_004)."""

    permission_classes = [IsWriter]

    def post(self, request):
        serializer = ChapterContentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class NovelChapterListView(generics.ListAPIView):
    """GET /novels/{id}/chapters/ — published chapters; `?include=all` adds drafts for the owner (req_007).
    POST — owner adds a chapter (req_004 Confirm)."""

    serializer_class = ChapterListItemSerializer
    pagination_class = None  # API_SPEC: not paginated

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else [IsWriter()]

    def _novel(self):
        if not hasattr(self, "_novel_obj"):
            novel = get_object_or_404(visible_novels(), pk=self.kwargs["novel_id"])
            check_novel_access(self.request.user, novel)
            self._novel_obj = novel
        return self._novel_obj

    def _include(self, novel):
        include = self.request.query_params.get("include")
        return include if include in ("all", "deleted") and _is_owner(self.request.user, novel) else None

    def get_queryset(self):
        novel = self._novel()
        include = self._include(novel)
        if include == "all":
            return all_active_chapters(novel)
        if include == "deleted":  # the owner's restorable chapters (req_029)
            return restorable(novel.chapters.all(), self.request.user).order_by("position")
        return published_chapters(novel)

    def get_serializer_class(self):
        if self.request.method == "GET" and self._include(self._novel()) == "deleted":
            return DeletedChapterSerializer
        return ChapterListItemSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.request.method == "GET":
            context["read_ids"] = read_chapter_ids(self.request, self._novel())  # "✓ Read" mark (req_007)
        return context

    def post(self, request, novel_id):
        novel = self._novel()
        if not _is_owner(request.user, novel):
            raise NotOwner()
        serializer = ChapterCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            Novel.objects.select_for_update().get(pk=novel.pk)  # serialise position numbering per novel
            now = timezone.now()
            chapter = Chapter.objects.create(
                novel=novel,
                title=data["title"],
                content_html=data["content_html"],
                position=next_position(novel),
                status=ChapterStatus.PUBLISHED,  # schedule.mode NOW (the only Phase 1 mode)
                published_at=now,
            )
            mark_published(novel, now)
        return Response(ChapterDetailSerializer(chapter, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class ChapterDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET (public; owner also sees own drafts) / PATCH / DELETE (owner) /chapters/{id}/ (req_006, req_009)."""

    serializer_class = ChapterDetailSerializer
    http_method_names = ["get", "patch", "delete", "options"]

    def get_queryset(self):
        return Chapter.objects.filter(
            state=ModerationState.ACTIVE, novel__state=ModerationState.ACTIVE
        ).exclude(novel__writer__in=site_banned_user_ids()).select_related("novel")

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else [IsWriter(), IsOwner()]

    def get_owner(self, chapter):
        return chapter.novel.writer

    def get_object(self):
        chapter = super().get_object()
        check_novel_access(self.request.user, chapter.novel)  # per-novel ban (req_013)
        # Not yet published → hidden from everyone except the owner (404, not 403).
        if chapter.status != ChapterStatus.PUBLISHED and not _is_owner(self.request.user, chapter.novel):
            raise Http404
        return chapter

    def retrieve(self, request, *args, **kwargs):
        chapter = self.get_object()
        if chapter.status == ChapterStatus.PUBLISHED:
            record_chapter_read(request, chapter)  # once per viewer per 24 h (req_008)
        return Response(self.get_serializer(chapter).data)

    def update(self, request, *args, **kwargs):
        chapter = self.get_object()
        serializer = ChapterUpdateSerializer(chapter, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        for field in ("title", "content_html"):
            if field in data:
                setattr(chapter, field, data[field])
        if data.get("schedule", {}).get("mode") == "NOW":  # publish a draft / scheduled chapter
            chapter.status = ChapterStatus.PUBLISHED
            chapter.published_at = timezone.now()
            chapter.publish_at = None
            mark_published(chapter.novel, chapter.published_at)
        chapter.save()
        return Response(ChapterDetailSerializer(chapter, context={"request": request}).data)

    def perform_destroy(self, chapter):
        soft_delete(chapter, self.request.user)  # restorable for 72 h (req_029)
        log_security_event("chapter_deleted", self.request, chapter_id=chapter.pk, novel_id=chapter.novel_id)


class ChapterRestoreView(APIView):
    """POST /chapters/{id}/restore/ — the owner undoes their deletion within 72 h, if the novel is visible (req_029)."""

    permission_classes = [IsWriter]

    def post(self, request, pk):
        chapter = get_object_or_404(Chapter.objects.select_related("novel"), pk=pk)
        if not visible_novels().filter(pk=chapter.novel_id).exists():
            raise Http404  # restore the novel first
        if chapter.novel.writer_id != request.user.id:
            raise NotOwner()
        check_novel_access(request.user, chapter.novel)
        restore(chapter, request.user)
        log_security_event("chapter_restored", request, chapter_id=chapter.pk, novel_id=chapter.novel_id)
        return Response(ChapterDetailSerializer(chapter, context={"request": request}).data)


IMAGE_MAX_BYTES = 5 * 1024 * 1024


class ChapterImageUploadView(APIView):
    """POST /images/ — Writer uploads an image for chapter content (req_010)."""

    permission_classes = [IsWriter]
    parser_classes = [MultiPartParser]

    def post(self, request):
        image = open_image(request.FILES.get("file"), IMAGE_MAX_BYTES)
        webp = to_webp(image)
        stored = ChapterImage(uploader=request.user, width=image.width, height=image.height, size_bytes=len(webp))
        stored.image.save("image.webp", ContentFile(webp), save=True)
        return Response({"id": stored.id, "url": stored.image.url, "width": stored.width,
                         "height": stored.height, "size_bytes": stored.size_bytes},
                        status=status.HTTP_201_CREATED)
