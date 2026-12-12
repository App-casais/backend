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

    def test_seed_command_loads_default_question_bank(self):
        call_command("seed")
        call_command("seed")
        self.assertEqual(Question.objects.count(), 420)
        self.assertEqual(Question.objects.filter(active=True).count(), 420)
        for model_id in (1, 2, 3):
            for level in range(1, 11):
                for rnd in (1, 2):
                    qs = Question.objects.filter(model_id=model_id, level_number=level, round_number=rnd)
                    self.assertEqual(sorted(qs.values_list("position", flat=True)), list(range(1, 8)))
                r1 = set(Question.objects.filter(model_id=model_id, level_number=level, round_number=1).values_list("prompt", flat=True))
                r2 = set(Question.objects.filter(model_id=model_id, level_number=level, round_number=2).values_list("prompt", flat=True))
                self.assertFalse(r1 & r2)

    def test_demo_catalog_does_not_clash_with_default_bank(self):
        call_command("seed", "--demo-catalog")
        self.assertEqual(Question.objects.count(), 420)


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
