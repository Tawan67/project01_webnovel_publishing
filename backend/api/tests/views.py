"""Test-only views that trigger the shared API behaviour (errors, pagination, CSRF).

Mounted by api/tests/urls.py through @override_settings(ROOT_URLCONF=...); never in production.
"""

from django.http import Http404
from rest_framework import exceptions, generics, serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from api.exceptions import APIError


class SampleConflict(APIError):
    status_code = 409
    default_code = "TAG_COOLDOWN"
    default_detail = "Tags can be changed again after the cooldown."


class TitleSerializer(serializers.Serializer):
    title = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "date_joined"]


class ValidationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        TitleSerializer(data=request.data).is_valid(raise_exception=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SignedInOnlyView(APIView):
    """Uses the default permission (IsAuthenticated)."""

    def get(self, request):
        return Response({"ok": True})

    def post(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)

    def patch(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class ForbiddenView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        raise exceptions.PermissionDenied()


class MissingView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        raise Http404


class ConflictView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        raise SampleConflict(details={"next_tag_change_at": "2026-12-14T09:00:00Z"})


class UserListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = UserSerializer
    queryset = User.objects.order_by("id")


class UserDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = UserSerializer
    queryset = User.objects.all()


class CrashView(APIView):
    """Raises an unexpected error with an internal detail that must not leak (TC-028-15)."""

    permission_classes = [AllowAny]

    def get(self, request):
        raise RuntimeError("db password is hunter2")
