from django.urls import path

from . import views_privacy as v

urlpatterns = [
    path("devices", v.DeviceListView.as_view(), name="devices"),
    path("devices/<uuid:device_id>", v.DeviceDetailView.as_view(), name="device-detail"),
    path("me/export", v.ExportView.as_view(), name="me-export"),
    path("admin/metrics", v.MetricsView.as_view(), name="admin-metrics"),
]
