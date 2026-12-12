"""Regras de revelação, pontuação, compartilhamento e prêmio."""
from django.db import transaction

from . import crypto
from .errors import AppError
from .helpers import now
from .models import Answer, Comment, Guess, Reflection, RevealSeen, RewardChoice, Round, RoundResult
from .services_progression import on_round_concluded

State = Round.State
REVEALED = (State.REVELACAO, State.PREMIACAO, State.CONCLUIDO)

SUGGESTIONS = {
    "match": "Vocês pensaram parecido aqui. Que tal contar um ao outro o que está por trás dessa escolha?",
    "diff": "Aqui as respostas foram diferentes, e isso é normal. Se quiserem, conversem sobre como cada um enxerga o tema.",
}
THEME_SUGGESTIONS = {
    "match": {"comunicação": "Vocês se entenderam bem neste ponto de comunicação. Vale lembrar um momento em que isso funcionou?"},
    "diff": {"comunicação": "Cada um comunica de um jeito. Se quiserem, contem como preferem ser ouvidos."},
}


def suggestion_for(theme, matched):
    """Texto curto e neutro por tema e por coincidência (sem IA)."""
    kind = "match" if matched else "diff"
    return THEME_SUGGESTIONS[kind].get((theme or "").lower(), SUGGESTIONS[kind])


def winner_of(score_j1, score_j2):
    if score_j1 == score_j2:
        return RoundResult.Winner.TIE
    return RoundResult.Winner.J1 if score_j1 > score_j2 else RoundResult.Winner.J2


def score_round(round_obj):
    """Pura: devolve (score_j1, score_j2, winner) sem gravar nada."""
    answers = {(a.user_id, a.question_id): a.selected_option for a in Answer.objects.filter(round=round_obj)}
    scores = {round_obj.j1_user_id: 0, round_obj.j2_user_id: 0}
    other = {round_obj.j1_user_id: round_obj.j2_user_id, round_obj.j2_user_id: round_obj.j1_user_id}
    for g in Guess.objects.filter(round=round_obj):
        if g.guesser_user_id in scores and answers.get((other[g.guesser_user_id], g.question_id)) == g.guessed_option:
            scores[g.guesser_user_id] += 1
    s1, s2 = scores[round_obj.j1_user_id], scores[round_obj.j2_user_id]
    return s1, s2, winner_of(s1, s2)


def compute_result(round_obj):
    """Idempotente: cria o RoundResult imutável se ainda não existir."""
    existing = RoundResult.objects.filter(round=round_obj).first()
    if existing:
        return existing
    s1, s2, winner = score_round(round_obj)
    result, _ = RoundResult.objects.get_or_create(
        round=round_obj, defaults={"score_j1": s1, "score_j2": s2, "winner": winner})
    return result


def require_revealed(round_obj):
    if round_obj.state not in REVEALED:
        raise AppError("round_state_invalid", "Round is not in a valid state for this action.", 409)


def build_reveal(round_obj, user):
    require_revealed(round_obj)
    result = compute_result(round_obj)
    me_is_j1 = round_obj.j1_user_id == user.id
    partner_id = round_obj.j2_user_id if me_is_j1 else round_obj.j1_user_id
    answers = {(a.user_id, a.question_id): a for a in Answer.objects.filter(round=round_obj).select_related("comment")}
    guesses = {(g.guesser_user_id, g.question_id): g.guessed_option for g in Guess.objects.filter(round=round_obj)}
    marks = {r.question_id: r.mark for r in Reflection.objects.filter(round=round_obj, user=user)}
    mine, theirs = result.score_j1, result.score_j2
    if not me_is_j1:
        mine, theirs = theirs, mine
    winner = "TIE" if result.winner == "TIE" else ("ME" if (result.winner == "J1") == me_is_j1 else "PARTNER")
    items = []
    for rq in round_obj.round_questions.select_related("question").order_by("position"):
        q, qid = rq.question, rq.question_id
        my, pa = answers.get((user.id, qid)), answers.get((partner_id, qid))
        my_guess, partner_guess = guesses.get((user.id, qid)), guesses.get((partner_id, qid))
        partner_hidden = pa is None or pa.withdrawn_at is not None
        my_comment = _comment_of(my)
        partner_comment = None
        if pa is not None and not partner_hidden:
            c = _comment_row(pa)
            if c is not None and c.share_with_partner:
                partner_comment = crypto.decrypt(c.body_encrypted)
        my_correct = pa is not None and my_guess is not None and my_guess == pa.selected_option
        partner_correct = my is not None and partner_guess is not None and partner_guess == my.selected_option
        items.append({
            "question_id": qid, "prompt": q.prompt, "options": q.options,
            "my_answer": my.selected_option if my else None,
            "partner_guess_on_me": partner_guess,
            "partner_answer": None if partner_hidden else pa.selected_option,
            "my_guess_on_partner": my_guess,
            "my_guess_correct": my_correct, "partner_guess_correct": partner_correct,
            "partner_comment": partner_comment, "my_comment": my_comment,
            "conversation_suggestion": suggestion_for(q.theme, my_correct or partner_correct),
            "my_reflection": marks.get(qid),
            "my_withdrawn": bool(my and my.withdrawn_at),
            "my_share_comment": bool(my and (c := _comment_row(my)) is not None and c.share_with_partner),
        })
    return {"level_number": round_obj.level_number, "round_number": round_obj.round_number, "concluded_at": round_obj.closed_at or round_obj.updated_at, "scores": {"me": mine, "partner": theirs, "winner": winner}, "items": items}


def _comment_row(answer):
    try:
        return answer.comment
    except Comment.DoesNotExist:
        return None


def _comment_of(answer):
    c = _comment_row(answer) if answer else None
    return crypto.decrypt(c.body_encrypted) if c else None


@transaction.atomic
def mark_seen(round_obj, user):
    round_obj = Round.objects.select_for_update().get(pk=round_obj.pk)
    require_revealed(round_obj)
    RevealSeen.objects.get_or_create(round=round_obj, user=user)
    if round_obj.state == State.REVELACAO and RevealSeen.objects.filter(round=round_obj).count() >= 2:
        round_obj.state = State.PREMIACAO
        round_obj.save(update_fields=["state", "updated_at"])
    return round_obj.state


def set_reflection(round_obj, user, question_id, mark):
    require_revealed(round_obj)
    if mark not in Reflection.Mark.values:
        raise AppError("validation_error", "Invalid mark.", 422)
    if not round_obj.round_questions.filter(question_id=question_id).exists():
        raise AppError("not_found", "Resource not found.", 404)
    Reflection.objects.update_or_create(round=round_obj, user=user, question_id=question_id, defaults={"mark": mark})


@transaction.atomic
def update_sharing(round_obj, user, question_id, body):
    require_revealed(round_obj)
    answer = Answer.objects.select_for_update().filter(round=round_obj, user=user, question_id=question_id).first()
    if answer is None:
        raise AppError("not_found", "Resource not found.", 404)
    share, withdrawn = body.get("share_comment"), body.get("withdrawn")
    if any(v is not None and not isinstance(v, bool) for v in (share, withdrawn)) or (share is None and withdrawn is None):
        raise AppError("validation_error", "Provide share_comment and/or withdrawn as booleans.", 422)
    if withdrawn is False or (answer.withdrawn_at and share):
        raise AppError("conflict", "Withdrawal is irreversible.", 409)
    comment = _comment_row(answer)
    if share is not None and comment is not None:
        comment.share_with_partner = bool(share) and not withdrawn
        comment.save(update_fields=["share_with_partner", "updated_at"])
    if withdrawn:
        if not answer.withdrawn_at:
            answer.withdrawn_at = now()
            answer.save(update_fields=["withdrawn_at", "updated_at"])
        if comment is not None and comment.share_with_partner:
            comment.share_with_partner = False
            comment.save(update_fields=["share_with_partner", "updated_at"])
    return answer


def _winner_user_id(round_obj):
    result = compute_result(round_obj)
    if result.winner == "TIE":
        return None
    return round_obj.j1_user_id if result.winner == "J1" else round_obj.j2_user_id


def _conclude(round_obj, choice):
    stamp = now()
    choice.chosen_at = stamp
    choice.save(update_fields=["chosen_at", "confirmed_by", "updated_at"])
    round_obj.state = State.CONCLUIDO
    round_obj.closed_at = stamp
    round_obj.save(update_fields=["state", "closed_at", "updated_at"])
    on_round_concluded(round_obj)


@transaction.atomic
def choose_reward(round_obj, user, reward_id):
    """Vencedor escolhe; em empate, propõe (a confirmação vem do outro)."""
    round_obj = Round.objects.select_for_update().get(pk=round_obj.pk)
    if round_obj.state != State.PREMIACAO:
        raise AppError("round_state_invalid", "Round is not in a valid state for this action.", 409)
    winner_id = _winner_user_id(round_obj)
    if winner_id is not None and winner_id != user.id:
        raise AppError("forbidden", "Only the winner can choose the reward.", 403)
    reward = round_obj.couple.rewards.filter(id=reward_id, level_number=round_obj.level_number, track_id=round_obj.enrollment.track_id).exclude(status="REMOVED").first() if _is_uuid(reward_id) else None
    if reward is None:
        raise AppError("validation_error", "Reward must be an accepted reward for this level.", 422)
    choice, _ = RewardChoice.objects.update_or_create(
        round=round_obj, defaults={"couple_reward": reward, "proposed_by": user, "confirmed_by": None})
    if winner_id is not None:
        _conclude(round_obj, choice)
    return round_obj.state


@transaction.atomic
def confirm_reward(round_obj, user):
    round_obj = Round.objects.select_for_update().get(pk=round_obj.pk)
    if round_obj.state != State.PREMIACAO:
        raise AppError("round_state_invalid", "Round is not in a valid state for this action.", 409)
    choice = RewardChoice.objects.filter(round=round_obj, confirmed_by__isnull=True, chosen_at__isnull=True).first()
    if choice is None:
        raise AppError("round_state_invalid", "No reward proposal to confirm.", 409)
    if choice.proposed_by_id == user.id:
        raise AppError("forbidden", "The other partner must confirm the reward.", 403)
    choice.confirmed_by = user
    _conclude(round_obj, choice)
    return round_obj.state


def _is_uuid(value):
    import uuid
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False
