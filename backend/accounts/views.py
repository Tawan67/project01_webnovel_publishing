from django.contrib.auth import get_user_model, logout
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.security import log_security_event
from moderation.services import site_banned_user_ids
from novels.services import writer_stats

from .serializers import MeSerializer, RoleSerializer, UserPublicSerializer


class CsrfView(APIView):
    """GET /auth/csrf/ — sets the csrftoken cookie the SPA sends back as X-CSRFToken."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    http_method_names = ["get", "patch", "options"]
    write_throttle_scope = "profile"  # req_028 A06: the display name is public, 10 changes per hour (GET not counted)

    def get_object(self):
        return self.request.user


class RoleView(APIView):
    """POST /me/role/ — switch between READER and WRITER (req_003). Admin is not selectable."""

    def post(self, request):
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        old_role = request.user.active_role
        request.user.switch_role(serializer.validated_data["role"])
        log_security_event("role_switch", request, old=old_role, new=request.user.active_role)
        return Response(MeSerializer(request.user).data)


class WriterView(APIView):
    """GET /writers/{id}/ — Writer info page (req_016). The novels come from GET /novels/?writer={id}.
    404 for unknown or deactivated users and for site-banned ones (their content is hidden, req_013)."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        users = get_user_model().objects.filter(is_active=True).exclude(pk__in=site_banned_user_ids())
        writer = get_object_or_404(users, pk=pk)
        return Response({
            "writer": UserPublicSerializer(writer).data,
            **writer_stats(writer),
            "joined_at": writer.date_joined,
        })
