from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services_couple
from .helpers import couple_for, data, partner_for, user_only

TAGS = ["couple"]


def _couple_data(couple, partner):
    return {"id": str(couple.id), "partner": {"display_name": partner.display_name}, "linked_at": couple.linked_at}


class InviteView(APIView):
    @extend_schema(request=None, responses={201: OpenApiTypes.OBJECT}, tags=TAGS)
    def post(self, request):
        code, expires_at = services_couple.create_invite(user_only(request))
        return Response({"code": code, "expires_at": expires_at}, status=201)


class InviteAcceptView(APIView):
    @extend_schema(request=OpenApiTypes.OBJECT, responses={201: OpenApiTypes.OBJECT}, tags=TAGS)
    def post(self, request):
        user = user_only(request)
        couple, owner = services_couple.accept_invite(user, data(request).get("code"))
        return Response({"couple": _couple_data(couple, owner)}, status=201)


class MyCoupleView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        user = user_only(request)
        couple = couple_for(user)
        return Response(_couple_data(couple, partner_for(couple, user)))

    @extend_schema(responses={204: None}, tags=TAGS)
    def delete(self, request):
        services_couple.unlink(couple_for(user_only(request)))
        return Response(status=204)
