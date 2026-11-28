from django.urls import path

from . import views_tracks as v

urlpatterns = [
    path("tracks", v.TrackListView.as_view(), name="tracks"),
    path("couples/me/enrollment", v.EnrollmentView.as_view(), name="enrollment"),
    path("couples/me/enrollment/accept", v.EnrollmentAcceptView.as_view(), name="enrollment-accept"),
    path("couples/me/enrollment/decline", v.EnrollmentDeclineView.as_view(), name="enrollment-decline"),
    path("couples/me/levels", v.LevelListView.as_view(), name="levels"),
    path("reward-suggestions", v.SuggestionListView.as_view(), name="reward-suggestions"),
    path("couples/me/rewards", v.RewardListView.as_view(), name="rewards"),
    path("couples/me/rewards/<str:reward_id>/accept", v.RewardAcceptView.as_view(), name="reward-accept"),
    path("couples/me/rewards/<str:reward_id>", v.RewardDetailView.as_view(), name="reward-detail"),
]
