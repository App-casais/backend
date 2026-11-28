import io
import json
import logging
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from apps.core.logging import JsonFormatter, SensitiveDataFilter, redact
from apps.core.models import AuditLog, User
from apps.core.security import verify_password


class HealthTests(TestCase):
    def test_health_and_ready(self):
        client = APIClient()
        self.assertEqual(client.get("/api/v1/health/").status_code, 200)
        self.assertEqual(client.get("/api/v1/ready/").status_code, 200)

    def test_ready_returns_503_when_db_down(self):
        with mock.patch.object(connection, "cursor", side_effect=Exception("down")):
            self.assertEqual(APIClient().get("/api/v1/ready/").status_code, 503)


class ErrorFormatTests(TestCase):
    def test_error_shapes(self):
        client = APIClient()
        for response, code in ((client.get("/api/v1/me"), "unauthorized"), (client.get("/nope"), "not_found"),
                               (client.post("/api/v1/auth/login", {}, format="json"), "unauthorized")):
            self.assertEqual(response.json()["error"]["code"], code)

    def test_unhandled_exception_is_generic_500(self):
        client = APIClient(raise_request_exception=False)
        with mock.patch("apps.core.views.PingListCreateView.list", side_effect=RuntimeError("secret detail")):
            response = client.get("/api/v1/pings/")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", response.content.decode())
        self.assertEqual(response.json()["error"]["code"], "internal_error")

    def test_request_id_header(self):
        self.assertTrue(APIClient().get("/api/v1/health/", HTTP_X_REQUEST_ID="abc")["X-Request-ID"] == "abc")


class LogFilterTests(SimpleTestCase):
    def test_redact(self):
        out = redact({"password": "x1", "ok": 1, "nested": {"Authorization": "Bearer abc"}})
        self.assertEqual(out["password"], "[redacted]")
        self.assertEqual(out["nested"]["Authorization"], "[redacted]")
        self.assertNotIn("hunter22", redact('body {"password": "hunter22", "a": 1}'))
        self.assertNotIn("tok123", redact("refresh_token=tok123&x=1"))

    def test_logger_output_has_no_secrets(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(JsonFormatter())
        handler.addFilter(SensitiveDataFilter())
        log = logging.getLogger("test.redaction")
        log.addHandler(handler)
        log.propagate = False
        log.warning("login %s", {"email": "a@b.c", "password": "hunter22"}, extra={"token": "tok123"})
        log.warning("raw password=hunter22")
        text = stream.getvalue()
        self.assertNotIn("hunter22", text)
        self.assertNotIn("tok123", text)
        self.assertIn("request_id", json.loads(text.splitlines()[0]))


class CreateAdminTests(TestCase):
    def test_create_admin(self):
        call_command("create_admin", "--email", "Root@Example.com", "--password", "long-enough-pass")
        admin = User.objects.get(email="root@example.com")
        self.assertEqual(admin.role, "admin")
        self.assertTrue(verify_password("long-enough-pass", admin.password_hash))
        self.assertTrue(AuditLog.objects.filter(action="admin.create", target_id=str(admin.id)).exists())
        with self.assertRaises(CommandError):
            call_command("create_admin", "--email", "root@example.com", "--password", "long-enough-pass")

    def test_short_password_rejected(self):
        with self.assertRaises(CommandError):
            call_command("create_admin", "--email", "r@example.com", "--password", "short")
