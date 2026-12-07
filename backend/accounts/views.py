from django.contrib.auth import logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.security import log_security_event

from .serializers import MeSerializer, RoleSerializer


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
