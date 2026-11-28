from django.urls import path

from . import views_couple

urlpatterns = [
    path("couples/invites", views_couple.InviteView.as_view(), name="couple-invite"),
    path("couples/invites/accept", views_couple.InviteAcceptView.as_view(), name="couple-invite-accept"),
    path("couples/me", views_couple.MyCoupleView.as_view(), name="couple-me"),
]
