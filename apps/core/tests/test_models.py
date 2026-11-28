from django.test import TestCase

from apps.core.models import Ping


class PingModelTests(TestCase):
    def test_uuid_and_timestamps(self):
        p = Ping.objects.create(message="x")
        self.assertEqual(len(str(p.id)), 36)
        self.assertIsNotNone(p.created_at)
        self.assertEqual(str(p), "x")
