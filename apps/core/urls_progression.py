from django.urls import path

from .views_progression import HistoryView, ReportView

urlpatterns = [
    path("couples/me/history", HistoryView.as_view()),
    path("couples/me/tracks/<int:track_id>/report", ReportView.as_view()),
]
