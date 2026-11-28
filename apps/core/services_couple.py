"""Regras do vínculo do casal."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import transaction

from . import helpers, security
from .errors import AppError
from .models import Couple, CoupleInvite, CoupleMember, TrackEnrollment, User

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
INVITE_HOURS = 72
ACCEPT_LIMIT = 10  # tentativas por minuto por usuário


def _not_found():
    return AppError("not_found", "Resource not found.", 404)


def create_invite(user):
    now = helpers.now()
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)
        if helpers.active_membership(user):
            raise AppError("conflict", "Already linked.", 409)
        CoupleInvite.objects.filter(created_by=user, used_at__isnull=True, cancelled_at__isnull=True).update(cancelled_at=now)
        code = "".join(secrets.choice(ALPHABET) for _ in range(10))
        invite = CoupleInvite.objects.create(code_hash=security.hash_token(code), created_by=user, expires_at=now + timedelta(hours=INVITE_HOURS))
    return code, invite.expires_at


def _check_rate(user):
    key = f"couple-accept:{user.pk}"
    cache.add(key, 0, 60)
    if cache.incr(key) > ACCEPT_LIMIT:
        raise AppError("rate_limited", "Too many attempts.", 429)


def accept_invite(user, code):
    _check_rate(user)
    code = str(code or "").strip().upper()
    now = helpers.now()
    with transaction.atomic():
        invite = CoupleInvite.objects.select_for_update().filter(code_hash=security.hash_token(code)).select_related("created_by").first()
        if not invite or invite.used_at or invite.cancelled_at or invite.expires_at <= now or invite.created_by_id == user.id:
            raise _not_found()
        owner = invite.created_by
        list(User.objects.select_for_update().filter(pk__in=[user.pk, owner.pk]).order_by("pk"))
        if owner.role != User.Role.USER or owner.deleted_at or helpers.active_membership(user) or helpers.active_membership(owner):
            raise _not_found()
        couple = Couple.objects.create(linked_at=now)
        CoupleMember.objects.bulk_create([CoupleMember(couple=couple, user=owner), CoupleMember(couple=couple, user=user)])
        invite.used_at, invite.used_by = now, user
        invite.save(update_fields=["used_at", "used_by", "updated_at"])
        CoupleInvite.objects.filter(created_by__in=[user, owner], used_at__isnull=True, cancelled_at__isnull=True).update(cancelled_at=now)
    return couple, owner


def unlink(couple):
    now = helpers.now()
    with transaction.atomic():
        couple.unlinked_at = now
        couple.purge_after = now + timedelta(days=settings.RETENTION_DAYS)
        couple.save(update_fields=["unlinked_at", "purge_after", "updated_at"])
        members = CoupleMember.objects.filter(couple=couple)
        user_ids = list(members.values_list("user_id", flat=True))
        members.filter(left_at__isnull=True).update(left_at=now)
        CoupleInvite.objects.filter(created_by_id__in=user_ids, used_at__isnull=True, cancelled_at__isnull=True).update(cancelled_at=now)
        TrackEnrollment.objects.filter(couple=couple, status__in=[TrackEnrollment.Status.PENDING, TrackEnrollment.Status.ACTIVE]) \
            .update(status=TrackEnrollment.Status.ARCHIVED, archived_at=now)
