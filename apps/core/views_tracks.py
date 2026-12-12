import re
import uuid

from django.db import transaction
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import AppError
from .helpers import couple_for, data, level_is_playable, now, role_in, track_is_playable, user_only
from .services_rounds import replay_status, track_finished
from .models import CoupleReward, Level, RewardSuggestion, Round, Track, TrackEnrollment

TAGS = ["tracks"]
Status = TrackEnrollment.Status
TITLE_MAX = 120  # limite do modelo (contrato falava em 140)


def _not_found():
    return AppError("not_found", "Resource not found.", 404)


def couple_has_accepted_reward(couple_id):
    return CoupleReward.objects.filter(couple_id=couple_id, status=CoupleReward.Status.ACCEPTED).exists()


def _enrollment_data(e):
    return {"track_id": e.track_id, "status": e.status, "accepted_by": [str(u) for u in e.accepted_by_user_ids], "proposed_by": str(e.proposed_by_id)}


def _locked_enrollments(couple):
    """Trava a linha do casal e devolve (pendente, ativa) dentro da transação."""
    type(couple).objects.select_for_update().get(pk=couple.pk)
    rows = TrackEnrollment.objects.filter(couple=couple, status__in=[Status.PENDING, Status.ACTIVE])
    return rows.filter(status=Status.PENDING).first(), rows.filter(status=Status.ACTIVE).first()


class TrackListView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        user_only(request)
        return Response([{"id": t.id, "name": t.name, "profile": t.profile, "levels_total": 10, "playable": track_is_playable(t.id)}
                         for t in Track.objects.order_by("id")])


class EnrollmentView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        couple = couple_for(user_only(request))
        rows = TrackEnrollment.objects.filter(couple=couple)
        pending = rows.filter(status=Status.PENDING).first()
        active = rows.filter(status=Status.ACTIVE).first()
        current = pending or active or rows.filter(status=Status.COMPLETED).order_by("-updated_at").first()
        if not current:
            raise _not_found()
        body = _enrollment_data(current)
        if pending and active:
            body["active_track_id"] = active.track_id
        return Response(body)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={201: OpenApiTypes.OBJECT}, tags=TAGS)
    def post(self, request):
        user = user_only(request)
        couple = couple_for(user)
        track_id = data(request).get("track_id")
        track = Track.objects.filter(pk=track_id).first() if isinstance(track_id, int) and not isinstance(track_id, bool) else None
        if not track:
            raise AppError("validation_error", "Unknown track.", 400)
        with transaction.atomic():
            pending, active = _locked_enrollments(couple)
            if not track_is_playable(track.id) or (active and active.track_id == track.id):
                raise AppError("conflict", "Track cannot be chosen.", 409)
            if pending:
                pending.status, pending.archived_at = Status.ARCHIVED, now()
                pending.save(update_fields=["status", "archived_at", "updated_at"])
            enrollment = TrackEnrollment.objects.create(couple=couple, track=track, status=Status.PENDING, proposed_by=user, accepted_by_user_ids=[str(user.id)])
        return Response({"enrollment": _enrollment_data(enrollment)}, status=201)


class EnrollmentAcceptView(APIView):
    @extend_schema(request=None, responses=OpenApiTypes.OBJECT, tags=TAGS)
    def post(self, request):
        user = user_only(request)
        couple = couple_for(user)
        with transaction.atomic():
            pending, active = _locked_enrollments(couple)
            if not pending:
                raise _not_found()
            if pending.proposed_by_id == user.id:
                raise AppError("forbidden", "Only the partner can accept.", 403)
            if active:
                active.status, active.archived_at = Status.ARCHIVED, now()
                active.save(update_fields=["status", "archived_at", "updated_at"])
            pending.status = Status.ACTIVE
            pending.accepted_by_user_ids = sorted({*map(str, pending.accepted_by_user_ids), str(user.id)})
            pending.save(update_fields=["status", "accepted_by_user_ids", "updated_at"])
        return Response({"enrollment": _enrollment_data(pending)})


class EnrollmentDeclineView(APIView):
    @extend_schema(request=None, responses={204: None}, tags=TAGS)
    def post(self, request):
        couple = couple_for(user_only(request))
        with transaction.atomic():
            pending, _ = _locked_enrollments(couple)
            if not pending:
                raise _not_found()
            pending.status, pending.archived_at = Status.ARCHIVED, now()
            pending.save(update_fields=["status", "archived_at", "updated_at"])
        return Response(status=204)


class LevelListView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        user = user_only(request)
        couple = couple_for(user)
        rows = TrackEnrollment.objects.filter(couple=couple)
        enrollment = rows.filter(status=Status.ACTIVE).first() or rows.filter(status=Status.COMPLETED).order_by("-updated_at").first()
        if not enrollment:
            raise _not_found()
        completed = enrollment.status == Status.COMPLETED
        by_level = {}
        for r in Round.objects.filter(enrollment=enrollment).select_related("result").order_by("round_number"):
            by_level.setdefault(r.level_number, {})[r.round_number] = r
        rounds = {n: rs.get(1) for n, rs in by_level.items()}
        finished = completed or track_finished(enrollment)
        body, prev_done = [], True
        for level in Level.objects.filter(track=enrollment.track).order_by("number"):
            rnd = rounds.get(level.number)
            item = {"number": level.number, "theme": level.theme}
            if rnd and rnd.state == Round.State.CONCLUIDO or completed:
                item["status"] = "DONE"
            elif rnd:
                item["status"] = "IN_PROGRESS"
            else:
                item["status"] = "AVAILABLE" if prev_done and level_is_playable(enrollment.track_id, level.number) else "LOCKED"
            level_rounds = by_level.get(level.number, {})
            current = level_rounds.get(2) or rnd
            item["rounds"] = [{"round_number": n, "round_id": str(r.id), "state": r.state} for n, r in sorted(level_rounds.items())]
            if current:
                item["current_round_id"], item["current_round_number"] = str(current.id), current.round_number
            item["replay_status"] = replay_status(enrollment, level.number, user)
            item["replay_available"] = bool(finished and rnd and rnd.state == Round.State.CONCLUIDO and 2 not in level_rounds
                                            and level_is_playable(enrollment.track_id, level.number, 2))
            if rnd:
                item["round_id"] = str(rnd.id)
                result = getattr(rnd, "result", None)
                if item["status"] == "DONE" and result:
                    mine_j1 = role_in(rnd, user) == "J1"
                    item["my_score"] = result.score_j1 if mine_j1 else result.score_j2
                    item["partner_score"] = result.score_j2 if mine_j1 else result.score_j1
            prev_done = item["status"] == "DONE"
            body.append(item)
        return Response(body)


def _active_track_id(couple):
    e = TrackEnrollment.objects.filter(couple=couple, status=TrackEnrollment.Status.ACTIVE).first()
    return e.track_id if e else None


def _reward_data(r, user=None):
    out = {"id": str(r.id), "title": r.title, "status": r.status, "level_number": r.level_number, "track_id": r.track_id,
           "proposed_by": str(r.proposed_by_id), "accepted_by": [str(u) for u in r.accepted_by_user_ids]}
    if user is not None:
        choice = r.rewardchoice_set.filter(chosen_at__isnull=False).select_related("round__result").first()
        result = getattr(choice.round, "result", None) if choice else None
        winner = None
        if result:
            winner = "TIE" if result.winner == "TIE" else ("ME" if (result.winner == "J1") == (choice.round.j1_user_id == user.id) else "PARTNER")
        out.update(chosen=choice is not None, winner=winner, won_round_id=str(choice.round_id) if choice else None)
    return out


def _reward_for(couple, reward_id):
    try:
        uuid.UUID(str(reward_id))
    except ValueError:
        raise _not_found()
    reward = CoupleReward.objects.filter(pk=reward_id, couple=couple).exclude(status=CoupleReward.Status.REMOVED).first()
    if not reward:
        raise _not_found()
    return reward


def _suggestion_data(s):
    return {"id": str(s.id), "code": s.code, "title": s.title, "description": s.description,
            "track_id": s.track_id, "level_number": s.level_number}


class SuggestionListView(APIView):
    """Sugestões de prêmio do nível (trilha) ATIVO; `level_number` filtra a fase (4 sugestões por fase)."""
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        user = user_only(request)
        track_id = request.query_params.get("track_id")
        if track_id is None:
            try:
                track_id = _active_track_id(couple_for(user))
            except AppError:
                track_id = None
        if track_id is None:
            return Response([])
        if not str(track_id).isdigit():
            raise AppError("validation_error", "Invalid track_id.", 400)
        qs = RewardSuggestion.objects.filter(track_id=int(track_id))
        level = request.query_params.get("level_number")
        if level is not None:
            if not level.isdigit():
                raise AppError("validation_error", "Invalid level_number.", 400)
            qs = qs.filter(level_number=int(level))
        return Response([_suggestion_data(s) for s in qs.order_by("level_number", "position")])


class RewardListView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=TAGS)
    def get(self, request):
        user = user_only(request)
        couple = couple_for(user)
        rewards = CoupleReward.objects.filter(couple=couple).exclude(status=CoupleReward.Status.REMOVED).order_by("created_at")
        level = request.query_params.get("level_number")
        if level is not None:
            if not level.isdigit():
                raise AppError("validation_error", "Invalid level_number.", 400)
            # a fase pertence ao nível (trilha) ATIVO: fase 1 do nível 1 ≠ fase 1 do nível 3
            track_id = request.query_params.get("track_id") or _active_track_id(couple)
            rewards = rewards.filter(level_number=int(level), track_id=track_id)
        # a sugestão do parceiro fica em segredo até a fase chegar na premiação
        revealed = set(Round.objects.filter(couple=couple, state__in=[Round.State.PREMIACAO, Round.State.CONCLUIDO])
                       .values_list("enrollment__track_id", "level_number"))
        out = []
        for r in rewards:
            d = _reward_data(r, user)
            if not d["chosen"] and r.proposed_by_id != user.id and (r.track_id, r.level_number) not in revealed:
                d["title"], d["hidden"] = "", True
            out.append(d)
        return Response(out)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={201: OpenApiTypes.OBJECT}, tags=TAGS)
    def post(self, request):
        user = user_only(request)
        couple = couple_for(user)
        body = data(request)
        level = body.get("level_number")
        if isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 10:
            raise AppError("validation_error", "Invalid level_number.", 400)
        if body.get("suggestion_id") is not None:
            try:
                suggestion = RewardSuggestion.objects.filter(pk=uuid.UUID(str(body["suggestion_id"]))).first()
            except ValueError:
                suggestion = None
            if not suggestion:
                raise _not_found()
            # a sugestão pronta tem que ser da fase pedida, no nível ativo
            if suggestion.level_number != level or suggestion.track_id != _active_track_id(couple):
                raise AppError("validation_error", "Suggestion does not belong to this phase.", 400)
            title = suggestion.title
        else:
            title = body.get("title")
            if not isinstance(title, str) or not (1 <= len(title.strip()) <= TITLE_MAX) or re.search(r"[<>]", title):
                raise AppError("validation_error", "Invalid title.", 400)
            title = title.strip()
        track_id = _active_track_id(couple)
        if track_id is None:
            raise AppError("enrollment_required", "An active track enrollment is required.", 409)
        # uma sugestão por pessoa por fase DE CADA NÍVEL: reenviar substitui a anterior (idempotente)
        reward = CoupleReward.objects.filter(couple=couple, proposed_by=user, level_number=level, track_id=track_id) \
            .exclude(status=CoupleReward.Status.REMOVED).filter(rewardchoice__isnull=True).first()
        if reward:
            reward.title = title
            reward.save(update_fields=["title", "updated_at"])
            return Response(_reward_data(reward, user))
        reward = CoupleReward.objects.create(couple=couple, title=title, proposed_by=user, level_number=level, track_id=track_id, accepted_by_user_ids=[str(user.id)])
        return Response(_reward_data(reward, user), status=201)


class RewardAcceptView(APIView):
    @extend_schema(request=None, responses=OpenApiTypes.OBJECT, tags=TAGS)
    def post(self, request, reward_id):
        user = user_only(request)
        couple = couple_for(user)
        with transaction.atomic():
            reward = _reward_for(couple, reward_id)
            reward = CoupleReward.objects.select_for_update().get(pk=reward.pk)
            if reward.status != CoupleReward.Status.PROPOSED or reward.proposed_by_id == user.id:
                raise AppError("conflict", "Reward cannot be accepted.", 409)
            reward.status = CoupleReward.Status.ACCEPTED
            reward.accepted_by_user_ids = sorted({*map(str, reward.accepted_by_user_ids), str(user.id)})
            reward.save(update_fields=["status", "accepted_by_user_ids", "updated_at"])
        return Response({"reward": _reward_data(reward)})


class RewardDetailView(APIView):
    @extend_schema(responses={204: None}, tags=TAGS)
    def delete(self, request, reward_id):
        reward = _reward_for(couple_for(user_only(request)), reward_id)
        reward.status = CoupleReward.Status.REMOVED
        reward.save(update_fields=["status", "updated_at"])
        return Response(status=204)
