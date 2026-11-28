"""Regras de privacidade: exportação, exclusão de conta, retenção e métricas agregadas."""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.db.models.deletion import ProtectedError

from . import crypto
from .helpers import now
from .models import Answer, Couple, CoupleMember, Device, Guess, MetricEvent, RefreshToken, Reflection, Round, RoundResult, User

logger = logging.getLogger(__name__)
MIN_METRIC_COUNT = 5  # k-anonimato


def track_event(event, track_id=None, level_number=None):
    """Incrementa o contador diário do evento (sem identificar usuário)."""
    bucket, _ = MetricEvent.objects.get_or_create(event=event, track_id=track_id, level_number=level_number, day=now().date())
    MetricEvent.objects.filter(pk=bucket.pk).update(count=F("count") + 1)


def metrics():
    """Agregados por evento/modelo/nível; omite contagens abaixo de MIN_METRIC_COUNT."""
    rows = MetricEvent.objects.values("event", "track_id", "level_number").annotate(total=Sum("count")) \
        .filter(total__gte=MIN_METRIC_COUNT).order_by("event", "track_id", "level_number")
    return [{"event": r["event"], "track_id": r["track_id"], "level_number": r["level_number"], "count": r["total"]} for r in rows]


def export_data(user):
    """Dados do próprio usuário; nada do parceiro."""
    answers = Answer.objects.filter(user=user).select_related("comment").order_by("created_at")
    comments = []
    for answer in answers:
        comment = getattr(answer, "comment", None)
        if comment:
            comments.append({"answer_id": str(answer.id), "question_id": answer.question_id, "body": crypto.decrypt(comment.body_encrypted),
                             "share_with_partner": comment.share_with_partner})
    round_ids = {a.round_id for a in answers} | set(Guess.objects.filter(guesser_user=user).values_list("round_id", flat=True))
    return {
        "profile": {"id": str(user.id), "email": user.email, "display_name": user.display_name, "birth_date": user.birth_date.isoformat(),
                    "role": user.role, "created_at": user.created_at, "terms_accepted_at": user.terms_accepted_at},
        "answers": [{"round_id": str(a.round_id), "question_id": a.question_id, "content_version": a.content_version,
                     "selected_option": a.selected_option, "needs_context": a.needs_context, "submitted_at": a.submitted_at,
                     "withdrawn_at": a.withdrawn_at} for a in answers],
        "guesses": [{"round_id": str(g.round_id), "question_id": g.question_id, "guessed_option": g.guessed_option, "submitted_at": g.submitted_at}
                    for g in Guess.objects.filter(guesser_user=user).order_by("created_at")],
        "comments": comments,
        "reflections": [{"round_id": str(r.round_id), "question_id": r.question_id, "mark": r.mark}
                        for r in Reflection.objects.filter(user=user).order_by("created_at")],
        "results": [{"round_id": str(r.round_id), "score_j1": r.score_j1, "score_j2": r.score_j2, "winner": r.winner}
                    for r in RoundResult.objects.filter(round_id__in=round_ids)],
    }


def delete_account(user):
    """Soft delete: marca, revoga sessões, apaga devices e desfaz o vínculo (purga agendada)."""
    moment = now()
    with transaction.atomic():
        User.objects.filter(pk=user.pk).update(deleted_at=moment)
        RefreshToken.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=moment)
        Device.objects.filter(user=user).delete()
        for member in CoupleMember.objects.filter(user=user, left_at__isnull=True):
            member.left_at = moment
            member.save(update_fields=["left_at", "updated_at"])
            Couple.objects.filter(pk=member.couple_id, unlinked_at__isnull=True).update(
                unlinked_at=moment, purge_after=moment + timedelta(days=settings.RETENTION_DAYS))


def purge_expired():
    """Apaga definitivamente casais vencidos e usuários excluídos após a retenção. Devolve (couples, users)."""
    moment = now()
    couples = users = 0
    with transaction.atomic():
        expired_users = User.objects.filter(deleted_at__lte=moment - timedelta(days=settings.RETENTION_DAYS))
        couple_ids = set(Couple.objects.filter(purge_after__lte=moment, unlinked_at__isnull=False).values_list("id", flat=True))
        couple_ids |= set(CoupleMember.objects.filter(user__in=expired_users).values_list("couple_id", flat=True))
        for couple in Couple.objects.filter(id__in=couple_ids):
            Round.objects.filter(couple=couple).delete()  # antes do casal: PROTECT em enrollment/reward
            couple.delete()
            couples += 1
    for user in User.objects.filter(deleted_at__lte=moment - timedelta(days=settings.RETENTION_DAYS)):
        try:
            user.delete()
            users += 1
        except ProtectedError:
            logger.warning("purge skipped user=%s (protected references)", user.id)
    return couples, users
