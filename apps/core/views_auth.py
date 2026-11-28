from datetime import date, timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import AppError
from .helpers import active_membership
from .models import RefreshToken, User
from .security import hash_password, hash_token, issue_access_token, new_refresh_token, verify_password


def _data(request):
    return request.data if isinstance(request.data, dict) else {}


def _actor(request):
    if not isinstance(getattr(request, "user", None), User):
        raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401)
    return request.user


def _user_data(user):
    membership = active_membership(user) if user.role == User.Role.USER else None
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name, "role": user.role, "couple_id": str(membership.couple_id) if membership else None}


def _throttle(request, action, email):
    """Rate limit simples em cache (por IP e por e-mail); 0 desliga."""
    for scope, limit in (("ip", settings.AUTH_RATE_LIMIT_IP), ("email", settings.AUTH_RATE_LIMIT_EMAIL)):
        if not limit:
            continue
        who = request.META.get("REMOTE_ADDR", "") if scope == "ip" else email
        key = f"rl:{action}:{scope}:{hash_token(who)}"
        cache.add(key, 0, settings.AUTH_RATE_LIMIT_WINDOW)
        if cache.incr(key) > limit:
            raise AppError("rate_limited", "Too many requests. Try again later.", 429)


def _issue_tokens(user):
    refresh_token = new_refresh_token()
    RefreshToken.objects.create(user=user, token_hash=hash_token(refresh_token), expires_at=timezone.now() + timedelta(days=settings.REFRESH_TOKEN_DAYS))
    return {"access_token": issue_access_token(user), "refresh_token": refresh_token}


class AuthView(APIView):
    authentication_classes = []
    permission_classes = []
    action = None

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT, tags=["auth"])
    def post(self, request):
        body = _data(request)
        email = body.get("email")
        email = email.strip().lower() if isinstance(email, str) else ""
        if self.action in ("register", "login"):
            _throttle(request, self.action, email)
        if self.action == "register":
            try:
                validate_email(email)
            except ValidationError as exc:
                raise AppError("validation_error", "Invalid email.", 400) from exc
            if not isinstance(body.get("display_name"), str) or not body["display_name"].strip():
                raise AppError("validation_error", "Display name is required.", 400)
            try:
                birth_date = date.fromisoformat(body.get("birth_date"))
            except (TypeError, ValueError) as exc:
                raise AppError("validation_error", "Invalid birth date.", 400) from exc
            today = date.today()
            if (birth_date.year, birth_date.month, birth_date.day) > (today.year - 18, today.month, today.day):
                raise AppError("underage", "You must be at least 18 years old.", 422)
            if not body.get("accepts_terms"):
                raise AppError("validation_error", "Terms must be accepted.", 400)
            try:
                user = User.objects.create(email=email, password_hash=hash_password(body.get("password", "")), display_name=str(body.get("display_name", "")).strip(), birth_date=birth_date, terms_accepted_at=timezone.now())
            except IntegrityError as exc:
                raise AppError("conflict", "Account could not be created.", 409) from exc
            return Response({"user": _user_data(user), **_issue_tokens(user)}, status=201)
        if self.action == "login":
            user = User.objects.filter(email=email, deleted_at__isnull=True).first()
            password = body.get("password")
            if not user or not isinstance(password, str) or not verify_password(password, user.password_hash):
                raise AppError("unauthorized", "Invalid email or password.", 401)
            return Response({"user": _user_data(user), **_issue_tokens(user)})
        raw_token = body.get("refresh_token")
        if not isinstance(raw_token, str):
            raise AppError("validation_error", "Refresh token is required.", 400)
        token = RefreshToken.objects.select_related("user").filter(token_hash=hash_token(raw_token)).first()
        if self.action == "logout":
            if token and token.revoked_at is None:
                token.revoked_at = timezone.now()
                token.save(update_fields=["revoked_at", "updated_at"])
            return Response(status=204)
        if not token or token.revoked_at or token.expires_at <= timezone.now() or token.user.deleted_at:
            if token and token.revoked_at:
                RefreshToken.objects.filter(user=token.user, revoked_at__isnull=True).update(revoked_at=timezone.now())
            raise AppError("unauthorized", "Refresh token is invalid.", 401)
        with transaction.atomic():
            token.revoked_at = timezone.now()
            token.save(update_fields=["revoked_at", "updated_at"])
            result = _issue_tokens(token.user)
        return Response(result)


class MeView(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT, tags=["auth"])
    def get(self, request):
        return Response(_user_data(_actor(request)))

    @extend_schema(responses={202: None}, tags=["auth"])
    def delete(self, request):
        from .services_privacy import delete_account
        delete_account(_actor(request))
        return Response(status=202)
