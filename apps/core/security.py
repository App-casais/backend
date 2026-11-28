import hashlib
import secrets
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from django.conf import settings
from django.utils import timezone

from .errors import AppError

_hasher = PasswordHasher()


def hash_password(password):
    if not isinstance(password, str) or len(password) < 10:
        raise AppError("validation_error", "Password must contain at least 10 characters.", 400)
    return _hasher.hash(password)


def verify_password(password, password_hash):
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue_access_token(user):
    now = timezone.now()
    return jwt.encode({"sub": str(user.id), "role": user.role, "jti": secrets.token_urlsafe(12), "iat": now, "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)}, settings.JWT_SECRET, algorithm="HS256")


def decode_access_token(token):
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401) from exc


def new_refresh_token():
    return secrets.token_urlsafe(48)
