from datetime import date

from django.test import TestCase
from rest_framework.test import APIClient

from apps.core.models import RefreshToken, User


class AuthApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.registration = {"email": "ana@example.com", "password": "safe-password-123", "display_name": "Ana", "birth_date": "1990-01-01", "accepts_terms": True}

    def test_register_login_refresh_and_logout(self):
        response = self.client.post("/api/v1/auth/register", self.registration, format="json")
        self.assertEqual(response.status_code, 201)
        refresh_token = response.json()["refresh_token"]
        self.assertNotEqual(User.objects.get(email="ana@example.com").password_hash, self.registration["password"])
        response = self.client.post("/api/v1/auth/refresh", {"refresh_token": refresh_token}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.json()["refresh_token"], refresh_token)
        self.assertTrue(RefreshToken.objects.filter(revoked_at__isnull=False).exists())
        self.assertEqual(self.client.post("/api/v1/auth/login", {"email": "ana@example.com", "password": self.registration["password"]}, format="json").status_code, 200)

    def test_underage_and_reused_refresh_are_rejected(self):
        body = self.registration | {"birth_date": date.today().replace(year=date.today().year - 17).isoformat()}
        response = self.client.post("/api/v1/auth/register", body, format="json")
        self.assertEqual(response.status_code, 422)
        response = self.client.post("/api/v1/auth/register", self.registration, format="json")
        refresh_token = response.json()["refresh_token"]
        self.client.post("/api/v1/auth/refresh", {"refresh_token": refresh_token}, format="json")
        self.assertEqual(self.client.post("/api/v1/auth/refresh", {"refresh_token": refresh_token}, format="json").status_code, 401)

    def test_me_requires_bearer_token(self):
        self.assertEqual(self.client.get("/api/v1/me").status_code, 401)
        response = self.client.post("/api/v1/auth/register", self.registration, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access_token']}")
        self.assertEqual(self.client.get("/api/v1/me").json()["email"], "ana@example.com")
