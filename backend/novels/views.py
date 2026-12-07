from rest_framework import generics
from rest_framework.permissions import AllowAny

from api.permissions import IsOwner, IsWriter
from api.security import log_security_event

from .models import ModerationState, Novel
from .serializers import NovelDetailSerializer


def visible_novels():
    return (
        Novel.objects.filter(state=ModerationState.ACTIVE)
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

    def perform_destroy(self, novel):
        # Soft delete: the row stays for moderation; the novel and its chapters become 404.
        novel.state = ModerationState.DELETED
        novel.save(update_fields=["state", "updated_at"])
        log_security_event("novel_deleted", self.request, novel_id=novel.pk)
