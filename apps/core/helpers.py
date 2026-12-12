"""Helpers compartilhados pelas views das fases."""
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .errors import AppError
from .models import AuditLog, CoupleMember, Level, Question, Round, User


def data(request):
    return request.data if isinstance(request.data, dict) else {}


def actor(request):
    if not isinstance(getattr(request, "user", None), User):
        raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401)
    return request.user


def user_only(request):
    user = actor(request)
    if user.role != User.Role.USER:
        raise AppError("forbidden", "This operation is unavailable for this account.", 403)
    return user


def admin_only(request):
    user = actor(request)
    if user.role != User.Role.ADMIN:
        raise AppError("forbidden", "Administrator access is required.", 403)
    return user


def active_membership(user):
    return CoupleMember.objects.select_related("couple").filter(
        user=user, left_at__isnull=True, couple__unlinked_at__isnull=True).first()


def couple_for(user):
    """Casal ativo do usuário; 404 se não houver (não revela existência)."""
    membership = active_membership(user)
    if not membership:
        raise AppError("not_found", "Resource not found.", 404)
    return membership.couple


def partner_for(couple, user):
    member = CoupleMember.objects.select_related("user").filter(couple=couple, left_at__isnull=True).exclude(user=user).first()
    if not member:
        raise AppError("not_found", "Resource not found.", 404)
    return member.user


def audit(user, action, target, meta=None):
    """Auditoria sem conteúdo íntimo."""
    AuditLog.objects.create(actor=user, action=action, target_type=target.__class__.__name__,
                            target_id=str(target.pk), meta=meta or {})


def level_is_playable(track_id, level_number, round_number=1):
    """Nível jogável (na rodada) = 7 posições distintas com pergunta ativa."""
    return Question.objects.filter(model_id=track_id, level_number=level_number, round_number=round_number, active=True) \
        .values("position").distinct().count() == 7


def track_is_playable(track_id):
    return Level.objects.filter(track_id=track_id).count() == 10 and all(
        level_is_playable(track_id, n) for n in range(1, 11))


def round_for(request, round_id):
    """Rodada do casal do usuário (404 se de outro casal). Retorna (user, round)."""
    user = user_only(request)
    return user, get_object_or_404(Round, id=round_id, couple=couple_for(user))


def role_in(row, user):
    """'J1' ou 'J2'."""
    return "J1" if row.j1_user_id == user.id else "J2"


def now():
    return timezone.now()
