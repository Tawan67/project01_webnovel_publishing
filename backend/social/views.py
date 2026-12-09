from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.exceptions import NotOwner
from api.security import log_security_event
from chapters.services import readable_chapter_or_404
from moderation.services import check_novel_access, site_banned_user_ids
from novels.models import Novel
from novels.serializers import NovelCardSerializer
from novels.services import add_to_counter, visible_novels

from .models import Comment, Like
from .serializers import CommentCreateSerializer, CommentSerializer
from .services import liked_novel_ids


class NovelLikeView(APIView):
    """PUT (like) / DELETE (unlike) /novels/{id}/like/ — idempotent (req_012)."""

    http_method_names = ["put", "delete", "options"]
    write_throttle_scope = "like"  # req_028 A06

    def _novel(self, pk):
        novel = get_object_or_404(visible_novels(), pk=pk)
        check_novel_access(self.request.user, novel)  # per-novel ban (req_013)
        return novel

    def _result(self, novel, is_liked):
        total = Novel.objects.values_list("total_likes", flat=True).get(pk=novel.pk)
        return Response({"is_liked": is_liked, "total_likes": total})

    def put(self, request, pk):
        novel = self._novel(pk)
        try:
            with transaction.atomic():
                _, created = Like.objects.get_or_create(user=request.user, novel=novel)
                if created:
                    add_to_counter(novel.pk, "total_likes", 1)
        except IntegrityError:  # a parallel request from the same user already created it
            pass
        return self._result(novel, True)

    def delete(self, request, pk):
        novel = self._novel(pk)
        with transaction.atomic():
            deleted, _ = Like.objects.filter(user=request.user, novel=novel).delete()
            if deleted:
                add_to_counter(novel.pk, "total_likes", -deleted)
        return self._result(novel, False)


class ChapterCommentListView(generics.ListCreateAPIView):
    """GET (public, oldest first, paginated) / POST (user) /chapters/{id}/comments/ (req_012)."""

    serializer_class = CommentSerializer
    write_throttle_scope = "comment"  # req_028 A06: posting comments, 5 per minute per user

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else [IsAuthenticated()]

    def _chapter(self, pk):
        chapter = readable_chapter_or_404(pk)
        check_novel_access(self.request.user, chapter.novel)  # per-novel ban (req_013)
        return chapter

    def get_queryset(self):
        chapter = self._chapter(self.kwargs["pk"])
        return (
            Comment.objects.filter(chapter=chapter)
            .exclude(user__in=site_banned_user_ids())  # hidden while the author is site-banned (req_013)
            .select_related("user").order_by("created_at", "id")
        )

    def create(self, request, pk):
        chapter = self._chapter(pk)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = Comment.objects.create(chapter=chapter, user=request.user, body=serializer.validated_data["body"])
        data = CommentSerializer(comment, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    """PATCH /comments/{id}/ — the author edits (req_018) · DELETE — soft delete by the author or an admin."""

    http_method_names = ["patch", "delete", "options"]

    @property
    def write_throttle_scope(self):
        # Editing changes what others read: same 5 per minute as posting (req_028 A06). Deleting is not
        # limited, so an admin can remove a burst of spam.
        return "comment" if self.request.method == "PATCH" else None

    def patch(self, request, pk):
        comment = get_object_or_404(Comment.objects.filter(is_deleted=False), pk=pk)
        if comment.user_id != request.user.id:  # admins can delete, not edit (TC-018-05)
            raise NotOwner()
        chapter = readable_chapter_or_404(comment.chapter_id)  # same rules as posting
        check_novel_access(request.user, chapter.novel)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        body = serializer.validated_data["body"]
        if body != comment.body:
            comment.body = body
            comment.is_edited = True
            comment.save(update_fields=["body", "is_edited", "updated_at"])
        return Response(CommentSerializer(comment, context={"request": request}).data)

    def delete(self, request, pk):
        comment = get_object_or_404(Comment, pk=pk)
        is_author = comment.user_id == request.user.id
        if not (is_author or request.user.is_admin):
            raise NotOwner()
        if not comment.is_deleted:
            comment.soft_delete()
            if not is_author:
                log_security_event("comment_deleted_by_admin", request, comment_id=comment.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyLikesView(generics.ListAPIView):
    """GET /me/likes/ — novels the user likes, most recently updated first (req_021).
    Banned / deleted novels and novels of site-banned writers drop out (visible_novels)."""

    serializer_class = NovelCardSerializer

    def get_queryset(self):
        return (
            visible_novels()
            .filter(id__in=liked_novel_ids(self.request.user))
            .select_related("writer")
            .prefetch_related("tags")
            .order_by(F("last_published_at").desc(nulls_last=True), "-id")
        )
