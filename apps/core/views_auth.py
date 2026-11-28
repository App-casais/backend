from datetime import date, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import AppError
from .models import RefreshToken, User
from .security import hash_password, hash_token, issue_access_token, new_refresh_token, verify_password


def _data(request):
    return request.data if isinstance(request.data, dict) else {}


def _actor(request):
    if not isinstance(getattr(request, "user", None), User):
        raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401)
    return request.user


def _user_data(user):
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name, "role": user.role, "couple_id": None}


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
        if self.action == "register":
            try:
                birth_date = date.fromisoformat(body.get("birth_date", ""))
            except ValueError as exc:
                raise AppError("validation_error", "Invalid birth date.", 400) from exc
            if birth_date > date.today().replace(year=date.today().year - 18):
                raise AppError("underage", "You must be at least 18 years old.", 422)
            if not body.get("accepts_terms"):
                raise AppError("validation_error", "Terms must be accepted.", 400)
            try:
                user = User.objects.create(email=body.get("email", ""), password_hash=hash_password(body.get("password", "")), display_name=str(body.get("display_name", "")).strip(), birth_date=birth_date, terms_accepted_at=timezone.now())
            except IntegrityError as exc:
                raise AppError("conflict", "Account could not be created.", 409) from exc
            return Response({"user": _user_data(user), **_issue_tokens(user)}, status=201)
        if self.action == "login":
            user = User.objects.filter(email=str(body.get("email", "")).lower(), deleted_at__isnull=True).first()
            if not user or not verify_password(body.get("password", ""), user.password_hash):
                raise AppError("unauthorized", "Invalid email or password.", 401)
            return Response({"user": _user_data(user), **_issue_tokens(user)})
        raw_token = body.get("refresh_token", "")
        token = RefreshToken.objects.select_related("user").filter(token_hash=hash_token(raw_token)).first()
        if self.action == "logout":
            if token and token.revoked_at is None:
                token.revoked_at = timezone.now()
                token.save(update_fields=["revoked_at", "updated_at"])
            return Response(status=204)
        if not token or token.revoked_at or token.expires_at <= timezone.now():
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
