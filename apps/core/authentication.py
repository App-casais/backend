from rest_framework.authentication import BaseAuthentication
from drf_spectacular.extensions import OpenApiAuthenticationExtension

from .errors import AppError
from .models import User
from .security import decode_access_token


class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        if not header.startswith("Bearer "):
            raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401)
        payload = decode_access_token(header[7:])
        try:
            user = User.objects.get(id=payload["sub"], deleted_at__isnull=True)
        except (User.DoesNotExist, KeyError) as exc:
            raise AppError("unauthorized", "Authentication credentials were not provided or are invalid.", 401) from exc
        return user, payload


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "apps.core.authentication.JWTAuthentication"
    name = "bearerAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
