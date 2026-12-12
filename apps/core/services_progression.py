"""Progressão do casal. Chamado pelo fluxo de rodada (reveal-scoring) ao concluir uma rodada."""
from django.db import transaction

from .domain import build_report, is_countable
from .models import Answer, ConnectionReport, CoupleMember, Guess, Reflection, Round, TrackEnrollment

LEVELS = range(1, 11)


def report_rows(couple, track_id, user):
    """Linhas do relatório do usuário: seus palpites sobre respostas do parceiro ainda compartilhadas."""
    rounds = list(Round.objects.filter(couple=couple, enrollment__track_id=track_id, state=Round.State.CONCLUIDO))
    ids = [r.id for r in rounds]
    partner_of = {r.id: (r.j2_user_id if r.j1_user_id == user.id else r.j1_user_id) for r in rounds}
    answers = {(a.round_id, a.user_id, a.question_id): a for a in Answer.objects.filter(round_id__in=ids)}
    marks = {(m.round_id, m.question_id): m.mark for m in Reflection.objects.filter(round_id__in=ids, user=user)}
    rows = []
    guesses = Guess.objects.filter(round_id__in=ids, guesser_user=user).select_related("question").order_by("round__level_number", "round__round_number", "question__position")
    for g in guesses:
        answer = answers.get((g.round_id, partner_of[g.round_id], g.question_id))
        if not is_countable(answer):
            continue
        q = g.question
        rows.append({"question_id": q.question_id, "prompt": q.prompt, "theme": q.theme,
                     "correct": g.guessed_option == answer.selected_option, "mark": marks.get((g.round_id, q.question_id))})
    return rows


def refresh_report(couple, track_id):
    """Gera/atualiza o relatório de cada membro; retorna {user_id: report}."""
    data = {}
    for m in CoupleMember.objects.select_related("user").filter(couple=couple, left_at__isnull=True):
        data[str(m.user_id)] = build_report(report_rows(couple, track_id, m.user))
    ConnectionReport.objects.update_or_create(couple=couple, track_id=track_id, defaults={"data": {"by_user": data}})
    return data


def on_round_concluded(round_obj):
    """Se os 10 níveis da trilha estão concluídos, marca a inscrição COMPLETED e gera o relatório (idempotente)."""
    enrollment = round_obj.enrollment
    if round_obj.round_number != 1:
        return None  # a 2ª tentativa é opcional e não conclui a trilha
    done = set(Round.objects.filter(enrollment=enrollment, round_number=1, state=Round.State.CONCLUIDO).values_list("level_number", flat=True))
    done.add(round_obj.level_number)
    if not all(n in done for n in LEVELS):
        return None
    with transaction.atomic():
        first = enrollment.status != TrackEnrollment.Status.COMPLETED
        if first:
            enrollment.status = TrackEnrollment.Status.COMPLETED
            enrollment.save(update_fields=["status", "updated_at"])
        refresh_report(enrollment.couple, enrollment.track_id)
    if first:
        try:
            from .services_privacy import track_event
            track_event("track_completed", track_id=enrollment.track_id)
        except ImportError:
            pass
        except Exception:  # métrica nunca derruba a progressão
            pass
    return enrollment
