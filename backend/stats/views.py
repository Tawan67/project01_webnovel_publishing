from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from novels.serializers import NovelCardSerializer
from novels.services import recently_updated, visible_novels
from social.services import liked_novel_ids

from .recommendations import home_recommendations
from .services import record_site_visit

RECENTLY_UPDATED_MAX = 20
LIKED_RECENTLY_UPDATED_MAX = 10


def liked_recently_updated(user, limit):
    """The user's liked novels that have published chapters, newest update first (req_008)."""
    return (
        visible_novels().filter(id__in=liked_novel_ids(user), last_published_at__isnull=False)
        .select_related("writer").prefetch_related("tags").order_by("-last_published_at", "-id")[:limit]
    )


def _cards(novels):
    return NovelCardSerializer(novels, many=True).data


class HomeView(APIView):
    """GET /home/ (req_008): recently updated, Recommended (hourly snapshot), liked novels recently updated."""

    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user
        recommended = home_recommendations(user)
        liked = liked_recently_updated(user, LIKED_RECENTLY_UPDATED_MAX) if user.is_authenticated else None
        return Response({
            "recently_updated": _cards(recently_updated(RECENTLY_UPDATED_MAX)),
            "recommended": {key: _cards(novels) for key, novels in recommended.items()},
            "liked_recently_updated": None if liked is None else _cards(liked),
        })


class SiteVisitView(APIView):
    """POST /stats/visit/ — called once when the SPA loads; one SiteVisit per visitor per day (req_019)."""

    permission_classes = [AllowAny]  # guests are counted too; throttled like every other endpoint
    http_method_names = ["post", "options"]

    def post(self, request):
        record_site_visit(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
