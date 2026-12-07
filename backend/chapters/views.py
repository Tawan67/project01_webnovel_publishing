from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import AllowAny

from novels.models import ModerationState, Novel

from .serializers import ChapterListItemSerializer
from .services import all_active_chapters, published_chapters


class NovelChapterListView(generics.ListAPIView):
    """GET /novels/{id}/chapters/ — published chapters; `?include=all` adds drafts for the owner (req_007)."""

    serializer_class = ChapterListItemSerializer
    permission_classes = [AllowAny]
    pagination_class = None  # API_SPEC: not paginated

    def get_queryset(self):
        novel = get_object_or_404(Novel, pk=self.kwargs["novel_id"], state=ModerationState.ACTIVE)
        is_owner = self.request.user.is_authenticated and novel.writer_id == self.request.user.id
        if self.request.query_params.get("include") == "all" and is_owner:
            return all_active_chapters(novel)
        return published_chapters(novel)
