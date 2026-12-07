from django.http import JsonResponse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def _error(status, code, message):
    return JsonResponse({"error": {"code": code, "message": message, "details": {}}}, status=status)


def not_found(request, exception=None):
    """handler404: unknown URLs get the API error shape, never a debug / HTML page (req_028, A02)."""
    return _error(404, "NOT_FOUND", "Not found.")


def server_error(request):
    """handler500: no stack trace or internal message leaks to the client (req_028, A10)."""
    return _error(500, "INTERNAL_ERROR", "Something went wrong. Please try again later.")


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []  # CI and monitoring poll this

    def get(self, request):
        return Response({"status": "ok"})
