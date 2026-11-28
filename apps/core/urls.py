from django.urls import include, path

from . import views, views_auth

urlpatterns = [
    path("health/", views.HealthView.as_view(), name="health"),
    path("ready/", views.ReadyView.as_view(), name="ready"),
    path("pings/", views.PingListCreateView.as_view(), name="ping-list"),
    path("auth/register", views_auth.AuthView.as_view(action="register"), name="register"),
    path("auth/login", views_auth.AuthView.as_view(action="login"), name="login"),
    path("auth/refresh", views_auth.AuthView.as_view(action="refresh"), name="refresh"),
    path("auth/logout", views_auth.AuthView.as_view(action="logout"), name="logout"),
    path("me", views_auth.MeView.as_view(), name="me"),
    path("", include("apps.core.urls_catalog")),
    path("", include("apps.core.urls_couple")),
    path("", include("apps.core.urls_tracks")),
    path("", include("apps.core.urls_progression")),
    path("", include("apps.core.urls_privacy")),
    path("", include("apps.core.urls_rounds")),
    path("", include("apps.core.urls_reveal")),
]
