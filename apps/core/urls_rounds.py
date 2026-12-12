from django.urls import path

from . import views_rounds as v

urlpatterns = [
    path("levels/<int:level_number>/rounds", v.LevelRoundsView.as_view()),
    path("levels/<int:level_number>/replay", v.LevelReplayView.as_view()),
    path("rounds/<uuid:round_id>", v.RoundView.as_view()),
    path("rounds/<uuid:round_id>/step", v.StepView.as_view()),
    path("rounds/<uuid:round_id>/my-answers/submit", v.SubmitAnswersView.as_view()),
    path("rounds/<uuid:round_id>/my-answers/<str:question_id>", v.MyAnswerView.as_view()),
    path("rounds/<uuid:round_id>/my-guesses/submit", v.SubmitGuessesView.as_view()),
    path("rounds/<uuid:round_id>/my-guesses/<str:question_id>", v.MyGuessView.as_view()),
]
