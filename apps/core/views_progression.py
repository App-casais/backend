from django.db.models import F
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import AppError
from .helpers import couple_for, user_only
from .models import Level, Round, TrackEnrollment
from .services_progression import refresh_report


class HistoryView(APIView):
    @extend_schema(tags=["progression"], responses=OpenApiTypes.OBJECT, summary="Histórico de rodadas concluídas (só placar)",
                   parameters=[OpenApiParameter("limit", int), OpenApiParameter("cursor", str)])
    def get(self, request):
        user = user_only(request)
        couple = couple_for(user)
        try:
            limit = min(max(int(request.query_params.get("limit", 50)), 1), 100)
            offset = max(int(request.query_params.get("cursor") or 0), 0)
        except ValueError:
            raise AppError("validation_error", "Invalid pagination parameters.", 400)
        rounds = list(Round.objects.filter(couple=couple, state=Round.State.CONCLUIDO, result__isnull=False)
                      .select_related("result", "enrollment", "reward_choice__couple_reward")
                      .order_by(F("closed_at").desc(nulls_last=True), "-updated_at", "id")[offset:offset + limit + 1])
        themes = {(lv.track_id, lv.number): lv.theme for lv in Level.objects.filter(track_id__in={r.enrollment.track_id for r in rounds})}
        items = []
        for r in rounds[:limit]:
            mine_j1 = r.j1_user_id == user.id
            res = r.result
            mine, theirs = (res.score_j1, res.score_j2) if mine_j1 else (res.score_j2, res.score_j1)
            winner = "TIE" if res.winner == "TIE" else ("ME" if (res.winner == "J1") == mine_j1 else "PARTNER")
            choice = getattr(r, "reward_choice", None)
            items.append({"round_id": str(r.id), "track_id": r.enrollment.track_id, "level_number": r.level_number, "round_number": r.round_number,
                          "theme": themes.get((r.enrollment.track_id, r.level_number)), "my_score": mine, "partner_score": theirs,
                          "winner": winner, "reward_title": choice.couple_reward.title if choice else None,
                          "concluded_at": r.closed_at or r.updated_at})
        more = len(rounds) > limit
        return Response({"items": items, "next_cursor": str(offset + limit) if more else None})


class ReportView(APIView):
    @extend_schema(tags=["progression"], responses=OpenApiTypes.OBJECT, summary="Relatório de Conexão (404 até concluir a trilha)")
    def get(self, request, track_id):
        user = user_only(request)
        couple = couple_for(user)
        if not TrackEnrollment.objects.filter(couple=couple, track_id=track_id, status=TrackEnrollment.Status.COMPLETED).exists():
            raise AppError("not_found", "Resource not found.", 404)
        return Response(refresh_report(couple, track_id)[str(user.id)])
