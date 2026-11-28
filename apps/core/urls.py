from django.urls import path

from .views import HealthView, PingListCreateView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("pings/", PingListCreateView.as_view(), name="ping-list"),
]
