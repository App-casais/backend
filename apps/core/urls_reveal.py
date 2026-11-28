from django.urls import path

from . import views_reveal as v

urlpatterns = [
    path("rounds/<uuid:round_id>/reveal", v.RevealView.as_view()),
    path("rounds/<uuid:round_id>/reveal/seen", v.RevealSeenView.as_view()),
    path("rounds/<uuid:round_id>/reflections/<str:question_id>", v.ReflectionView.as_view()),
    path("rounds/<uuid:round_id>/answers/<str:question_id>/sharing", v.SharingView.as_view()),
    path("rounds/<uuid:round_id>/reward", v.RewardView.as_view()),
    path("rounds/<uuid:round_id>/reward/confirm", v.RewardConfirmView.as_view()),
]
