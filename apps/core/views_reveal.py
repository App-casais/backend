from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services_reveal as svc
from .helpers import data, round_for

TAGS = ["reveal"]


class RevealView(APIView):
    @extend_schema(tags=TAGS, responses={200: dict}, summary="Revelação da rodada")
    def get(self, request, round_id):
        user, rnd = round_for(request, round_id)
        return Response(svc.build_reveal(rnd, user))


class RevealSeenView(APIView):
    @extend_schema(tags=TAGS, request=None, responses={200: dict}, summary="Marca revelação como vista")
    def post(self, request, round_id):
        user, rnd = round_for(request, round_id)
        return Response({"state": svc.mark_seen(rnd, user)})


class ReflectionView(APIView):
    @extend_schema(tags=TAGS, request=dict, responses={200: dict}, summary="Reflexão privada")
    def put(self, request, round_id, question_id):
        user, rnd = round_for(request, round_id)
        mark = data(request).get("mark")
        svc.set_reflection(rnd, user, question_id, mark)
        return Response({"question_id": question_id, "mark": mark})


class SharingView(APIView):
    @extend_schema(tags=TAGS, request=dict, responses={200: dict}, summary="Compartilhamento/retirada da resposta")
    def patch(self, request, round_id, question_id):
        user, rnd = round_for(request, round_id)
        answer = svc.update_sharing(rnd, user, question_id, data(request))
        return Response({"question_id": question_id, "withdrawn": answer.withdrawn_at is not None})


class RewardView(APIView):
    @extend_schema(tags=TAGS, request=dict, responses={200: dict}, summary="Escolhe/propõe prêmio")
    def post(self, request, round_id):
        user, rnd = round_for(request, round_id)
        return Response({"state": svc.choose_reward(rnd, user, data(request).get("reward_id"))})


class RewardConfirmView(APIView):
    @extend_schema(tags=TAGS, request=None, responses={200: dict}, summary="Confirma prêmio proposto (empate)")
    def post(self, request, round_id):
        user, rnd = round_for(request, round_id)
        return Response({"state": svc.confirm_reward(rnd, user)})
