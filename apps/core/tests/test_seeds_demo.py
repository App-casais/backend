import io
import os
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.core import helpers
from apps.core.models import CoupleMember, Question, Track, User
from apps.core.seeds import seed_demo_catalog


class DemoCatalogTests(TestCase):
    def test_catalog_has_210_playable_questions_and_is_idempotent(self):
        seed_demo_catalog()
        seed_demo_catalog()
        self.assertEqual(Question.objects.count(), 210)
        self.assertTrue(all(helpers.track_is_playable(t.id) for t in Track.objects.all()))
        q = Question.objects.get(question_id="M1-001")
        self.assertEqual(len({q.option_a, q.option_b, q.option_c, q.option_d}), 4)
        self.assertTrue(all(1 <= x <= 5 for x in Question.objects.values_list("intimacy_level", flat=True)))

    @override_settings(DEBUG=True)
    def test_seed_command_generates_catalog_in_debug_unless_skipped(self):
        call_command("seed", "--no-demo-catalog")
        self.assertEqual(Question.objects.count(), 0)
        call_command("seed")
        self.assertEqual(Question.objects.count(), 210)

    @override_settings(DEBUG=False)
    def test_seed_command_skips_catalog_without_debug(self):
        call_command("seed")
        self.assertEqual(Question.objects.count(), 0)


class DemoUsersTests(TestCase):
    @override_settings(DEBUG=False)
    def test_demo_users_use_env_password_and_are_not_linked(self):
        with mock.patch.dict(os.environ, {"DEMO_PASSWORD": "demo-password-123"}):
            call_command("seed", "--demo-users")
            call_command("seed", "--demo-users")
        self.assertEqual(User.objects.filter(email__in=["ana@example.com", "leo@example.com"]).count(), 2)
        self.assertEqual(CoupleMember.objects.count(), 0)

    @override_settings(DEBUG=False)
    def test_generated_password_is_printed(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEMO_PASSWORD", None)
            call_command("seed", "--demo-users", stdout=out)
        self.assertIn("Senha das contas DEMO", out.getvalue())
