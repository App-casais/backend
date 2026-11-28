from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Ping
from .serializers import HealthSerializer, PingSerializer


class HealthView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(responses=HealthSerializer, tags=["core"], summary="Health check")
    def get(self, request):
        return Response({"status": "ok"})


class ReadyView(HealthView):
    @extend_schema(responses=HealthSerializer, tags=["core"], summary="Readiness check")
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            return Response({"status": "not_ready"}, status=503)
        return Response({"status": "ready"})


@extend_schema(tags=["core"])
class PingListCreateView(generics.ListCreateAPIView):
    queryset = Ping.objects.all()
    serializer_class = PingSerializer
    authentication_classes = []
    permission_classes = []
