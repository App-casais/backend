from datetime import timedelta

from django.test import TestCase, override_settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import Couple, CoupleMember, RefreshToken, User
from apps.core.security import hash_password, issue_access_token

BODY = {"email": "ana@example.com", "password": "safe-password-123", "display_name": "Ana", "birth_date": "1990-01-01", "accepts_terms": True}


class AuthExtraTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def post(self, path, body):
        return self.client.post(f"/api/v1/auth/{path}", body, format="json")

    def test_register_validation(self):
        for patch in ({"password": "short"}, {"email": "nope"}, {"email": None}, {"display_name": " "}, {"birth_date": None},
                      {"birth_date": "x"}, {"accepts_terms": False}):
            self.assertEqual(self.post("register", BODY | patch).status_code, 400, patch)
        self.assertEqual(User.objects.count(), 0)

    def test_register_lowercases_email_and_duplicate_is_neutral(self):
        self.assertEqual(self.post("register", BODY | {"email": "Ana@Example.com"}).status_code, 201)
        response = self.post("register", BODY)
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("exist", response.json()["error"]["message"].lower())

    def test_login_message_identical_and_role_never_from_body(self):
        self.post("register", BODY | {"role": "admin"})
        self.assertEqual(User.objects.get().role, "user")
        a = self.post("login", {"email": "ana@example.com", "password": "wrong-password-1"}).json()
        b = self.post("login", {"email": "ghost@example.com", "password": "wrong-password-1"}).json()
        self.assertEqual(a, b)
        self.assertEqual(self.post("login", {"email": "ana@example.com", "password": 123}).status_code, 401)

    def test_reuse_revokes_all_sessions(self):
        first = self.post("register", BODY).json()
        second = self.post("refresh", {"refresh_token": first["refresh_token"]}).json()
        self.assertEqual(self.post("refresh", {"refresh_token": first["refresh_token"]}).status_code, 401)
        self.assertEqual(self.post("refresh", {"refresh_token": second["refresh_token"]}).status_code, 401)
        self.assertFalse(RefreshToken.objects.filter(revoked_at__isnull=True).exists())

    def test_refresh_invalid_expired_and_logout(self):
        tokens = self.post("register", BODY).json()
        self.assertEqual(self.post("refresh", {}).status_code, 400)
        self.assertEqual(self.post("refresh", {"refresh_token": "bogus"}).status_code, 401)
        RefreshToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post("refresh", {"refresh_token": tokens["refresh_token"]}).status_code, 401)
        fresh = self.post("login", {"email": BODY["email"], "password": BODY["password"]}).json()
        self.assertEqual(self.post("logout", {"refresh_token": fresh["refresh_token"]}).status_code, 204)
        self.assertEqual(self.post("refresh", {"refresh_token": fresh["refresh_token"]}).status_code, 401)

    def test_refresh_tokens_stored_hashed(self):
        tokens = self.post("register", BODY).json()
        self.assertFalse(RefreshToken.objects.filter(token_hash=tokens["refresh_token"]).exists())

    def test_me_couple_id_and_invalid_tokens(self):
        user = User.objects.create(email="a@example.com", password_hash=hash_password("safe-password-123"), display_name="A", birth_date="1990-01-01", terms_accepted_at=timezone.now())
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_access_token(user)}")
        self.assertIsNone(self.client.get("/api/v1/me").json()["couple_id"])
        couple = Couple.objects.create()
        CoupleMember.objects.create(couple=couple, user=user)
        self.assertEqual(self.client.get("/api/v1/me").json()["couple_id"], str(couple.id))
        self.client.credentials(HTTP_AUTHORIZATION="Bearer garbage")
        self.assertEqual(self.client.get("/api/v1/me").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Basic abc")
        self.assertEqual(self.client.get("/api/v1/me").status_code, 401)

    def test_deleted_user_token_rejected(self):
        user = User.objects.create(email="d@example.com", password_hash="x", display_name="D", birth_date="1990-01-01", terms_accepted_at=timezone.now(), deleted_at=timezone.now())
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_access_token(user)}")
        self.assertEqual(self.client.get("/api/v1/me").status_code, 401)

    @override_settings(AUTH_RATE_LIMIT_EMAIL=3, AUTH_RATE_LIMIT_IP=0)
    def test_login_rate_limited_by_email(self):
        codes = [self.post("login", {"email": "x@example.com", "password": "wrong-password-1"}) for _ in range(4)]
        self.assertEqual([r.status_code for r in codes], [401, 401, 401, 429])
        self.assertEqual(codes[-1].json()["error"]["code"], "rate_limited")

    @override_settings(AUTH_RATE_LIMIT_IP=2, AUTH_RATE_LIMIT_EMAIL=0)
    def test_register_rate_limited_by_ip(self):
        statuses = [self.post("register", {}).status_code for _ in range(3)]
        self.assertEqual(statuses, [400, 400, 429])
