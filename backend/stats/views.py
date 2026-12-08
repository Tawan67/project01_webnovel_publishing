from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from novels.serializers import NovelCardSerializer
from novels.services import recently_updated

from .services import record_site_visit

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


class SiteVisitView(APIView):
    """POST /stats/visit/ — called once when the SPA loads; one SiteVisit per visitor per day (req_019)."""

    permission_classes = [AllowAny]  # guests are counted too; throttled like every other endpoint
    http_method_names = ["post", "options"]

    def post(self, request):
        record_site_visit(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
