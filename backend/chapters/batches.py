"""Mode 2: multi-file upload with preview, edit, Skip and ordering (req_005). API_SPEC.md → Upload Batches."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.exceptions import FileTooLarge, NotOwner, UnsupportedFileType
from api.permissions import IsOwner, IsWriter
from moderation.services import check_novel_access
from novels.models import ModerationState, Novel
from novels.services import mark_published

from .importing import (
    ALLOWED_EXTENSIONS,
    FILE_MAX_BYTES,
    UnreadableFile,
    extension,
    natural_key,
    read_chapter_file,
)
from .models import BatchStatus, Chapter, ChapterStatus, SortMode, UploadBatch
from .serializers import (
    BatchChapterSerializer,
    BatchChapterUpdateSerializer,
    BatchConfirmSerializer,
    BatchOrderSerializer,
    BatchSerializer,
)
from .services import batch_chapters, next_position

BATCH_MAX_FILES = 50


def _not_in_preview():
    return serializers.ValidationError("This batch is no longer in preview.")


def _read_files(files):
    """[(file_name, title, content_html)] in upload order, or raise one error that lists every bad file."""
    if not files:
        raise serializers.ValidationError({"files": ["Upload at least one .txt or .docx file."]})
    if len(files) > BATCH_MAX_FILES:
        raise serializers.ValidationError({"files": [f"Upload at most {BATCH_MAX_FILES} files at a time."]})

    wrong_type = [f.name for f in files if extension(f.name) not in ALLOWED_EXTENSIONS]
    if wrong_type:
        raise UnsupportedFileType("Only .txt and .docx files are accepted.", details={"files": wrong_type})
    too_large = [f.name for f in files if f.size > FILE_MAX_BYTES]
    if too_large:
        raise FileTooLarge("Each file must be 2 MB or smaller.",
                           details={"files": too_large, "max_bytes": FILE_MAX_BYTES})

    chapters, unreadable, empty = [], [], []
    for upload in files:
        try:
            title, content_html = read_chapter_file(upload)
        except UnreadableFile:
            unreadable.append(upload.name)
            continue
        if not content_html:
            empty.append(upload.name)
        chapters.append((upload.name, title, content_html))
    if unreadable:
        raise UnsupportedFileType("Some files could not be read. Use UTF-8 .txt files or .docx files.",
                                  details={"files": unreadable})
    if empty:
        raise serializers.ValidationError({"files": [f"{name}: the file has no text." for name in empty]})
    return chapters


def _apply_order(batch, ordered):
    """Give the batch's chapters their existing positions in the new order.
    (novel, position) is unique, so move them out of the way first."""
    positions = sorted(chapter.position for chapter in ordered)
    temporary = next_position(batch.novel)
    for i, chapter in enumerate(ordered):
        chapter.position = temporary + i
    Chapter.objects.bulk_update(ordered, ["position"])
    for chapter, position in zip(ordered, positions):
        chapter.position = position
    Chapter.objects.bulk_update(ordered, ["position"])


class NovelBatchCreateView(APIView):
    """POST /novels/{id}/batches/ — upload files; creates a batch of DRAFT chapters in upload order."""

    permission_classes = [IsWriter]
    parser_classes = [MultiPartParser]

    def post(self, request, novel_id):
        novel = get_object_or_404(Novel, pk=novel_id, state=ModerationState.ACTIVE)
        if novel.writer_id != request.user.id:
            raise NotOwner()
        check_novel_access(request.user, novel)  # per-novel ban (req_013)
        files = _read_files(request.FILES.getlist("files"))

        with transaction.atomic():
            Novel.objects.select_for_update().get(pk=novel.pk)  # serialise position numbering per novel
            batch = UploadBatch.objects.create(novel=novel, created_by=request.user)
            first = next_position(novel)
            Chapter.objects.bulk_create([
                Chapter(novel=novel, batch=batch, position=first + i, upload_order=i, file_name=name[:255],
                        title=title, content_html=content_html, status=ChapterStatus.DRAFT)
                for i, (name, title, content_html) in enumerate(files)
            ])
        return Response(BatchSerializer(batch).data, status=status.HTTP_201_CREATED)


class BatchMixin:
    permission_classes = [IsWriter, IsOwner]

    def get_owner(self, batch):
        return batch.novel.writer

    def get_batch(self, for_update=False):
        batches = UploadBatch.objects.filter(novel__state=ModerationState.ACTIVE).select_related("novel")
        if for_update:
            batches = batches.select_for_update(of=("self",))
        batch = get_object_or_404(batches, pk=self.kwargs["batch_id"])
        self.check_object_permissions(self.request, batch)
        check_novel_access(self.request.user, batch.novel)
        return batch


class BatchDetailView(BatchMixin, APIView):
    """GET / PATCH (order) / DELETE (cancel) /batches/{id}/."""

    def get(self, request, batch_id):
        return Response(BatchSerializer(self.get_batch()).data)

    @transaction.atomic
    def patch(self, request, batch_id):
        batch = self.get_batch(for_update=True)
        if batch.status != BatchStatus.PREVIEW:
            raise _not_in_preview()
        serializer = BatchOrderSerializer(data=request.data, context={"batch": batch})
        serializer.is_valid(raise_exception=True)
        sort_mode = serializer.validated_data["sort_mode"]

        chapters = list(batch_chapters(batch))
        if sort_mode == SortMode.UPLOAD_ORDER:
            chapters.sort(key=lambda c: c.upload_order)
        elif sort_mode == SortMode.ALPHABETICAL:
            chapters.sort(key=lambda c: (natural_key(c.file_name), c.upload_order))
        else:
            by_id = {chapter.id: chapter for chapter in chapters}
            chapters = [by_id[i] for i in serializer.validated_data["chapter_ids"]]
        _apply_order(batch, chapters)
        batch.sort_mode = sort_mode
        batch.save(update_fields=["sort_mode"])
        return Response(BatchSerializer(batch).data)

    @transaction.atomic
    def delete(self, request, batch_id):
        batch = self.get_batch(for_update=True)
        if batch.status != BatchStatus.PREVIEW:
            raise _not_in_preview()
        batch.chapters.filter(status=ChapterStatus.DRAFT).delete()  # never published, so nothing to keep
        batch.status = BatchStatus.CANCELLED
        batch.save(update_fields=["status"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class BatchChapterView(BatchMixin, APIView):
    """PATCH /batches/{id}/chapters/{chapter_id}/ — edit one chapter in the preview, or mark it reviewed."""

    @transaction.atomic
    def patch(self, request, batch_id, chapter_id):
        batch = self.get_batch(for_update=True)
        if batch.status != BatchStatus.PREVIEW:
            raise _not_in_preview()
        chapter = get_object_or_404(batch_chapters(batch), pk=chapter_id)
        serializer = BatchChapterUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(chapter, field, value)
        chapter.save()
        return Response(BatchChapterSerializer(chapter).data)


class BatchConfirmView(BatchMixin, APIView):
    """POST /batches/{id}/confirm/ — publish every chapter in the shown order (also what Skip calls)."""

    @transaction.atomic
    def post(self, request, batch_id):
        batch = self.get_batch(for_update=True)
        if batch.status != BatchStatus.PREVIEW:
            raise _not_in_preview()
        serializer = BatchConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        now = timezone.now()
        published = batch_chapters(batch).update(status=ChapterStatus.PUBLISHED, published_at=now, publish_at=None)
        if published:
            mark_published(batch.novel, now)
        batch.status = BatchStatus.CONFIRMED
        batch.schedule_mode = serializer.validated_data.get("schedule", {}).get("mode", "NOW")
        batch.save(update_fields=["status", "schedule_mode"])
        return Response(BatchSerializer(batch).data)
