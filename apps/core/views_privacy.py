from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services_privacy as svc
from .errors import AppError
from .helpers import actor, admin_only, data
from .models import Device


class DeviceListView(APIView):
    @extend_schema(tags=["privacy"], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        user, body = actor(request), data(request)
        token, platform = body.get("push_token"), body.get("platform")
        if not isinstance(token, str) or not token.strip() or len(token) > 512 or platform not in Device.Platform.values:
            raise AppError("validation_error", "Invalid device.", 400)
        device, created = Device.objects.update_or_create(
            user=user, push_token=token, defaults={"platform": platform, "last_seen_at": timezone.now()})
        return Response({"id": str(device.id)}, status=201 if created else 200)


class DeviceDetailView(APIView):
    @extend_schema(tags=["privacy"], responses={204: None})
    def delete(self, request, device_id):
        get_object_or_404(Device, id=device_id, user=actor(request)).delete()
        return Response(status=204)


class ExportView(APIView):
    @extend_schema(tags=["privacy"], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(svc.export_data(actor(request)))


class MetricsView(APIView):
    @extend_schema(tags=["admin-catalog"], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        admin_only(request)
        return Response({"items": svc.metrics()})
