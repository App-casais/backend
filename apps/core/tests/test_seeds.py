from django.core.management import call_command
from django.test import TestCase

from apps.core.models import Ping
from apps.core.seeds import PINGS


class SeedTests(TestCase):
    def test_seed_is_idempotent(self):
        call_command("seed")
        call_command("seed")
        self.assertEqual(Ping.objects.count(), len(PINGS))
