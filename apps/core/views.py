from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Ping
from .serializers import HealthSerializer, PingSerializer


class HealthView(APIView):
    authentication_classes: list = []
    permission_classes: list = []

    @extend_schema(responses=HealthSerializer, tags=["core"], summary="Health check")
    def get(self, request):
        return Response({"status": "ok"})


@extend_schema(tags=["core"])
class PingListCreateView(generics.ListCreateAPIView):
    """Lista e cria pings (API de teste inicial)."""

    queryset = Ping.objects.all()
    serializer_class = PingSerializer
    authentication_classes: list = []
    permission_classes: list = []
