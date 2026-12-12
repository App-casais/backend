"""Motor da rodada: criação, rascunhos, envios e máquina de estados (sem expor respostas do parceiro)."""
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from . import crypto
from .errors import AppError
from .helpers import couple_for, level_is_playable, partner_for, role_in, user_only
from .models import Answer, Comment, CoupleReward, Guess, Level, Question, ReplayRequest, Round, RoundQuestion, RoundResult, TrackEnrollment

S = Round.State
OPTIONS = {"A", "B", "C", "D"}
TOTAL = 7
MAX_COMMENT = 500
# estado -> (papel que age, ação). Responder sobre si ou palpitar sobre o parceiro.
TURNS = {S.RESPOSTAS_J1: ("J1", "ANSWER"), S.PALPITE_J2: ("J2", "GUESS"),
         S.RESPOSTAS_J2: ("J2", "ANSWER"), S.PALPITE_J1: ("J1", "GUESS")}
NEXT = {S.RESPOSTAS_J1: S.PALPITE_J2, S.PALPITE_J2: S.RESPOSTAS_J2,
        S.RESPOSTAS_J2: S.PALPITE_J1, S.PALPITE_J1: S.REVELACAO}


def invalid_state():
    return AppError("round_state_invalid", "Action is not valid for the current round state.", 409)


def invalid(message):
    return AppError("validation_error", message, 400)


def _active_enrollment(couple, level_number):
    enrollment = TrackEnrollment.objects.filter(couple=couple, status=TrackEnrollment.Status.ACTIVE).first()
    if not enrollment:
        raise AppError("enrollment_required", "An active track enrollment is required.", 409)
    if not Level.objects.filter(track_id=enrollment.track_id, number=level_number).exists():
        raise AppError("not_found", "Resource not found.", 404)
    return enrollment


def _require_rewards(couple, enrollment, level_number):
    """A fase só começa quando os DOIS já sugeriram o prêmio dela NESTE nível (uma sugestão por pessoa)."""
    suggested_by = CoupleReward.objects.filter(couple=couple, track_id=enrollment.track_id, level_number=level_number) \
        .exclude(status=CoupleReward.Status.REMOVED).values("proposed_by").distinct().count()
    if suggested_by < 2:
        raise AppError("rewards_required", "Both partners must suggest a reward for this level.", 409)


def _start_round(couple, enrollment, level_number, round_number, j1, j2):
    questions = Question.objects.filter(model_id=enrollment.track_id, level_number=level_number,
                                        round_number=round_number, active=True).order_by("position")
    try:
        with transaction.atomic():
            round_obj = Round.objects.create(couple=couple, enrollment=enrollment, level_number=level_number, round_number=round_number,
                                             state=S.RESPOSTAS_J1, j1_user=j1, j2_user=j2)
            RoundQuestion.objects.bulk_create([RoundQuestion(
                round=round_obj, question=q, content_version=q.content_version, position=q.position,
                snapshot={"prompt": q.prompt, "options": {"A": q.option_a, "B": q.option_b, "C": q.option_c, "D": q.option_d}})
                for q in questions])
    except IntegrityError as exc:
        raise AppError("conflict", "A round already exists for this level.", 409) from exc
    return round_obj


def create_round(user, level_number):
    """Cria a 1ª rodada do nível. A 2ª exige o aceite dos dois (ver request_replay)."""
    couple = couple_for(user)
    enrollment = _active_enrollment(couple, level_number)
    existing = enrollment.rounds.filter(level_number=level_number)
    if existing.filter(round_number=1).exists() and not existing.filter(round_number=2).exists():
        raise AppError("replay_not_agreed", "Playing a level again needs both partners to agree.", 409)
    if existing.exists():
        raise AppError("conflict", "A round already exists for this level.", 409)
    if level_number > 1 and not enrollment.rounds.filter(
            level_number=level_number - 1, round_number=1, state=S.CONCLUIDO).exists():
        raise AppError("level_locked", "Level is locked.", 409)
    if not level_is_playable(enrollment.track_id, level_number, 1):
        raise AppError("level_not_playable", "Level is not playable.", 409)
    _require_rewards(couple, enrollment, level_number)
    return _start_round(couple, enrollment, level_number, 1, user, partner_for(couple, user))


def replay_status(enrollment, level_number, user):
    """NONE | REQUESTED_BY_ME | REQUESTED_BY_PARTNER | AGREED."""
    req = ReplayRequest.objects.filter(enrollment=enrollment, level_number=level_number).first()
    if not req:
        return "NONE"
    if req.accepted_by_id:
        return "AGREED"
    return "REQUESTED_BY_ME" if req.requested_by_id == user.id else "REQUESTED_BY_PARTNER"


def track_finished(enrollment):
    """Todos os níveis da trilha com a rodada 1 concluída (a repetição só abre no fim da trilha)."""
    levels = set(Level.objects.filter(track_id=enrollment.track_id).values_list("number", flat=True))
    done = set(enrollment.rounds.filter(round_number=1, state=S.CONCLUIDO).values_list("level_number", flat=True))
    return bool(levels) and levels <= done


def request_replay(user, level_number):
    """Pede (ou aceita) jogar o nível de novo, só depois de concluir a trilha. Devolve (status, rodada|None);
    a rodada 2 nasce quando os dois aceitam."""
    couple = couple_for(user)
    enrollment = TrackEnrollment.objects.filter(
        couple=couple, status__in=[TrackEnrollment.Status.ACTIVE, TrackEnrollment.Status.COMPLETED]).order_by("-updated_at").first()
    if not enrollment:
        raise AppError("enrollment_required", "An active track enrollment is required.", 409)
    if not Level.objects.filter(track_id=enrollment.track_id, number=level_number).exists():
        raise AppError("not_found", "Resource not found.", 404)
    if not track_finished(enrollment):
        raise AppError("replay_not_available", "Levels can only be replayed after finishing the whole track.", 409)
    first = enrollment.rounds.filter(level_number=level_number, round_number=1).first()
    if not first or first.state != S.CONCLUIDO:
        raise AppError("replay_not_available", "The first round must be finished before playing again.", 409)
    if enrollment.rounds.filter(level_number=level_number, round_number=2).exists():
        raise AppError("conflict", "This level was already played twice.", 409)
    if not level_is_playable(enrollment.track_id, level_number, 2):
        raise AppError("level_not_playable", "Level is not playable.", 409)
    _require_rewards(couple, enrollment, level_number)
    req, created = ReplayRequest.objects.select_for_update().get_or_create(
        enrollment=enrollment, level_number=level_number, defaults={"requested_by": user})
    if created or req.requested_by_id == user.id:
        return "REQUESTED_BY_ME", None
    # o parceiro já tinha pedido: aceite mútuo, quem pediu primeiro é J1
    req.accepted_by, req.accepted_at = user, timezone.now()
    req.save(update_fields=["accepted_by", "accepted_at", "updated_at"])
    return "AGREED", _start_round(couple, enrollment, level_number, 2, req.requested_by, user)


def cancel_replay(user, level_number):
    """Retira/recusa o pedido pendente (qualquer um dos dois)."""
    couple = couple_for(user)
    enrollment = TrackEnrollment.objects.filter(
        couple=couple, status__in=[TrackEnrollment.Status.ACTIVE, TrackEnrollment.Status.COMPLETED]).order_by("-updated_at").first()
    if not enrollment:
        raise AppError("not_found", "Resource not found.", 404)
    deleted, _ = ReplayRequest.objects.filter(enrollment=enrollment, level_number=level_number, accepted_by__isnull=True).delete()
    if not deleted:
        raise AppError("not_found", "Resource not found.", 404)


def locked_round(request, round_id):
    """Rodada do casal do usuário com lock de linha (usar dentro de transaction.atomic)."""
    user = user_only(request)
    get_object_or_404(Round, id=round_id, couple=couple_for(user))
    return user, Round.objects.select_for_update().get(id=round_id)


def level_theme(round_obj):
    level = Level.objects.filter(track_id=round_obj.enrollment.track_id, number=round_obj.level_number).first()
    return level.theme if level else ""


def round_data(round_obj, user):
    out = {"id": str(round_obj.id), "level_number": round_obj.level_number, "round_number": round_obj.round_number, "theme": level_theme(round_obj),
           "state": round_obj.state, "my_role": role_in(round_obj, user)}
    choice = getattr(round_obj, "reward_choice", None)
    if choice:
        out["reward_title"] = choice.couple_reward.title
    return out


def _my_turn(round_obj, user, action):
    turn = TURNS.get(round_obj.state)
    if not turn or turn != (role_in(round_obj, user), action):
        raise invalid_state()


def _answerer(round_obj, user, action):
    """Quem é o respondente da vez: o próprio usuário (ANSWER) ou o parceiro (GUESS)."""
    return user if action == "ANSWER" else (round_obj.j2_user if user.id == round_obj.j1_user_id else round_obj.j1_user)


def _round_question(round_obj, question_id):
    return get_object_or_404(RoundQuestion, round=round_obj, question_id=question_id)


def save_answer(round_obj, user, question_id, body):
    _my_turn(round_obj, user, "ANSWER")
    rq = _round_question(round_obj, question_id)
    option = body.get("selected_option")
    comment = body.get("comment")
    if option not in OPTIONS:
        raise invalid("selected_option must be A, B, C or D.")
    if comment is not None and (not isinstance(comment, str) or len(comment) > MAX_COMMENT):
        raise invalid(f"comment must be a string up to {MAX_COMMENT} characters.")
    answer, _ = Answer.objects.get_or_create(round=round_obj, user=user, question_id=question_id,
                                             defaults={"content_version": rq.content_version, "selected_option": option})
    if answer.submitted_at:
        raise invalid_state()
    answer.selected_option = option
    answer.needs_context = bool(body.get("needs_context", False))
    answer.save()
    if comment:
        Comment.objects.update_or_create(answer=answer, defaults={
            "body_encrypted": crypto.encrypt(comment), "share_with_partner": bool(body.get("share_comment", False))})
    else:
        Comment.objects.filter(answer=answer).delete()


def save_guess(round_obj, user, question_id, body):
    _my_turn(round_obj, user, "GUESS")
    _round_question(round_obj, question_id)
    option = body.get("guessed_option")
    if option not in OPTIONS:
        raise invalid("guessed_option must be A, B, C or D.")
    guess, _ = Guess.objects.get_or_create(round=round_obj, guesser_user=user, question_id=question_id,
                                           defaults={"guessed_option": option})
    if guess.submitted_at:
        raise invalid_state()
    guess.guessed_option = option
    guess.save()


def _advance(round_obj):
    round_obj.state = NEXT[round_obj.state]
    round_obj.save(update_fields=["state", "updated_at"])


def partial_score(round_obj, user):
    """Acertos do usuário nos próprios palpites já enviados (None se ainda não palpitou)."""
    guesses = Guess.objects.filter(round=round_obj, guesser_user=user, submitted_at__isnull=False)
    if guesses.count() < TOTAL:
        return None
    partner_id = round_obj.j2_user_id if user.id == round_obj.j1_user_id else round_obj.j1_user_id
    truth = dict(Answer.objects.filter(round=round_obj, user_id=partner_id).values_list("question_id", "selected_option"))
    return sum(1 for g in guesses if truth.get(g.question_id) == g.guessed_option)


def submit_answers(round_obj, user):
    """Idempotente: reenvio de quem já enviou devolve o estado atual sem nova transição."""
    mine = Answer.objects.filter(round=round_obj, user=user)
    if mine.filter(submitted_at__isnull=False).count() >= TOTAL:
        return round_obj.state
    _my_turn(round_obj, user, "ANSWER")
    if mine.count() < TOTAL:
        raise invalid("All 7 answers are required.")
    mine.update(submitted_at=timezone.now())
    _advance(round_obj)
    return round_obj.state


def submit_guesses(round_obj, user):
    mine = Guess.objects.filter(round=round_obj, guesser_user=user)
    if mine.filter(submitted_at__isnull=False).count() < TOTAL:
        _my_turn(round_obj, user, "GUESS")
        if mine.count() < TOTAL:
            raise invalid("All 7 guesses are required.")
        mine.update(submitted_at=timezone.now())
        _advance(round_obj)
    return round_obj.state, partial_score(round_obj, user)


def _post_reveal_action(round_obj, user):
    role = role_in(round_obj, user)
    if round_obj.state == S.REVELACAO:
        return "REVEAL"
    if round_obj.state == S.CONCLUIDO:
        return "DONE"
    choice = getattr(round_obj, "reward_choice", None)
    if choice and not choice.confirmed_by_id:
        return "WAIT" if choice.proposed_by_id == user.id else "CONFIRM_REWARD"
    result = RoundResult.objects.filter(round=round_obj).first()
    if result and result.winner in ("J1", "J2") and result.winner != role:
        return "WAIT"
    return "CHOOSE_REWARD"


def step_data(round_obj, user):
    turn = TURNS.get(round_obj.state)
    if not turn:
        action = _post_reveal_action(round_obj, user)
    else:
        action = turn[1] if turn[0] == role_in(round_obj, user) else "WAIT"
    questions, done = [], 0
    if action in ("ANSWER", "GUESS"):
        if action == "ANSWER":
            rows = {a.question_id: a for a in Answer.objects.filter(round=round_obj, user=user).select_related("comment")}
        else:
            rows = {g.question_id: g for g in Guess.objects.filter(round=round_obj, guesser_user=user)}
        done = len(rows)
        for rq in round_obj.round_questions.order_by("position"):
            row = rows.get(rq.question_id)
            draft = None
            if row and action == "GUESS":
                draft = {"guessed_option": row.guessed_option}
            elif row:
                comment = getattr(row, "comment", None)
                draft = {"selected_option": row.selected_option, "comment": crypto.decrypt(comment.body_encrypted) if comment else None,
                         "needs_context": row.needs_context, "share_comment": comment.share_with_partner if comment else False}
            questions.append({"question_id": rq.question_id, "content_version": rq.content_version, "position": rq.position,
                              "prompt": rq.snapshot["prompt"], "options": rq.snapshot["options"], "draft": draft})
    else:
        done = TOTAL
    return {"state": round_obj.state, "action": action, "questions": questions,
            "progress": {"done": done, "total": TOTAL}, "partial_score": partial_score(round_obj, user)}
