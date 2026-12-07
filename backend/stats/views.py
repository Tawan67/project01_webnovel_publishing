from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from novels.serializers import NovelCardSerializer
from novels.services import recently_updated

RECENTLY_UPDATED_MAX = 20


class HomeView(APIView):
    """GET /home/ (req_008). Phase 1: recently_updated only; the rest arrives in Phase 3."""

    permission_classes = [AllowAny]

    def get(self, request):
        novels = recently_updated(RECENTLY_UPDATED_MAX)
        return Response({
            "recently_updated": NovelCardSerializer(novels, many=True).data,
            "recommended": {"most_liked": [], "most_read": []},  # Phase 3 (likes / reads)
            "liked_recently_updated": [] if request.user.is_authenticated else None,  # Phase 3
        })
