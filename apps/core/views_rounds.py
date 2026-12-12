from django.db import transaction
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services_rounds as svc
from .helpers import data, round_for, user_only

TAG = ["rounds"]
DOC = dict(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT, tags=TAG)


class LevelRoundsView(APIView):
    @extend_schema(**DOC, summary="Cria a rodada do nível (quem chama é J1)")
    def post(self, request, level_number):
        user = user_only(request)
        with transaction.atomic():
            round_obj = svc.create_round(user, level_number)
        return Response({"round": svc.round_data(round_obj, user)}, status=201)


class LevelReplayView(APIView):
    @extend_schema(**DOC, summary="Pede ou aceita jogar o nível pela 2ª vez (a rodada 2 só abre com o aceite dos dois)")
    def post(self, request, level_number):
        user = user_only(request)
        with transaction.atomic():
            status, round_obj = svc.request_replay(user, level_number)
        body = {"replay_status": status}
        if round_obj:
            body["round"] = svc.round_data(round_obj, user)
        return Response(body, status=201 if round_obj else 202)

    @extend_schema(request=None, responses={204: None}, tags=TAG, summary="Retira ou recusa o pedido pendente")
    def delete(self, request, level_number):
        user = user_only(request)
        with transaction.atomic():
            svc.cancel_replay(user, level_number)
        return Response(status=204)


class RoundView(APIView):
    @extend_schema(**DOC, summary="Estado da rodada")
    def get(self, request, round_id):
        user, round_obj = round_for(request, round_id)
        return Response(svc.round_data(round_obj, user))


class StepView(APIView):
    @extend_schema(**DOC, summary="Próximo passo do usuário na rodada")
    def get(self, request, round_id):
        user, round_obj = round_for(request, round_id)
        return Response(svc.step_data(round_obj, user))


class _LockedAction(APIView):
    """Executa `run(round, user, request, **kwargs)` com a rodada travada."""

    def handle(self, request, round_id, **kwargs):
        with transaction.atomic():
            user, round_obj = svc.locked_round(request, round_id)
            return Response(self.run(round_obj, user, request, **kwargs))


class MyAnswerView(_LockedAction):
    @extend_schema(**DOC, summary="Salva rascunho de resposta")
    def put(self, request, round_id, question_id):
        return self.handle(request, round_id, question_id=question_id)

    def run(self, round_obj, user, request, question_id):
        svc.save_answer(round_obj, user, question_id, data(request))
        return {}


class SubmitAnswersView(_LockedAction):
    @extend_schema(**DOC, summary="Envia as 7 respostas")
    def post(self, request, round_id):
        return self.handle(request, round_id)

    def run(self, round_obj, user, request):
        return {"state": svc.submit_answers(round_obj, user)}


class MyGuessView(_LockedAction):
    @extend_schema(**DOC, summary="Salva rascunho de palpite")
    def put(self, request, round_id, question_id):
        return self.handle(request, round_id, question_id=question_id)

    def run(self, round_obj, user, request, question_id):
        svc.save_guess(round_obj, user, question_id, data(request))
        return {}


class SubmitGuessesView(_LockedAction):
    @extend_schema(**DOC, summary="Envia os 7 palpites")
    def post(self, request, round_id):
        return self.handle(request, round_id)

    def run(self, round_obj, user, request):
        state, score = svc.submit_guesses(round_obj, user)
        return {"state": state, "partial_score": score}
