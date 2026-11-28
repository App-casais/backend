from rest_framework.test import APITestCase

from apps.core.models import Ping


class HealthApiTests(APITestCase):
    def test_health(self):
        r = self.client.get("/api/v1/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok"})


class PingApiTests(APITestCase):
    def test_create_and_list(self):
        r = self.client.post("/api/v1/pings/", {"message": " oi "}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["message"], "oi")
        r = self.client.get("/api/v1/pings/")
        self.assertEqual(r.json()["count"], 1)

    def test_blank_message_rejected(self):
        r = self.client.post("/api/v1/pings/", {"message": "  "}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_list_empty(self):
        self.assertEqual(Ping.objects.count(), 0)
        self.assertEqual(self.client.get("/api/v1/pings/").json()["results"], [])


class DocsTests(APITestCase):
    def test_schema_and_swagger(self):
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
