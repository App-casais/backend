from datetime import date, timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import crypto, notifications, security, services_privacy
from apps.core.models import (Answer, Comment, Couple, CoupleMember, Device, Guess, MetricEvent, Question, RefreshToken, Round,
                              RoundResult, Track, TrackEnrollment, User)

API = "/api/v1/"


def make_user(email, role="user"):
    return User.objects.create(email=email, password_hash=security.hash_password("safe-password-123"), display_name="X",
                               birth_date=date(1990, 1, 1), terms_accepted_at=timezone.now(), role=role)


def client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")
    return c


class PrivacyTests(TestCase):
    def setUp(self):
        self.a, self.b = make_user("a@example.com"), make_user("b@example.com")
        self.ca, self.cb = client_for(self.a), client_for(self.b)
        Track.objects.get_or_create(id=1, defaults={"name": "T", "profile": "p"})
        self.couple = Couple.objects.create()
        for u in (self.a, self.b):
            CoupleMember.objects.create(couple=self.couple, user=u)
        enrollment = TrackEnrollment.objects.create(couple=self.couple, track_id=1, status="ACTIVE", proposed_by=self.a)
        self.round = Round.objects.create(couple=self.couple, enrollment=enrollment, level_number=1, j1_user=self.a, j2_user=self.b)
        self.q = Question.objects.create(question_id="M1-001", model_id=1, level_number=1, position=1, prompt="p", option_a="a",
                                         option_b="b", option_c="c", option_d="d", theme="t", intimacy_level=1)
        for u, text in ((self.a, "segredo-a"), (self.b, "segredo-b")):
            ans = Answer.objects.create(round=self.round, user=u, question=self.q, content_version=1, selected_option="A")
            Comment.objects.create(answer=ans, body_encrypted=crypto.encrypt(text))
            Guess.objects.create(round=self.round, guesser_user=u, question=self.q, guessed_option="B")
        RoundResult.objects.create(round=self.round, score_j1=1, score_j2=0, winner="J1")

    def test_devices(self):
        body = {"push_token": "tok", "platform": "ios"}
        r = self.ca.post(API + "devices", body, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.ca.post(API + "devices", body, format="json").status_code, 200)
        self.assertEqual(Device.objects.count(), 1)
        self.assertEqual(self.ca.post(API + "devices", {"push_token": "t", "platform": "web"}, format="json").status_code, 400)
        self.assertEqual(self.cb.delete(API + f"devices/{r.json()['id']}").status_code, 404)
        self.assertEqual(self.ca.delete(API + f"devices/{r.json()['id']}").status_code, 204)
        self.assertEqual(Device.objects.count(), 0)

    def test_export_only_own_data(self):
        r = self.ca.get(API + "me/export")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["profile"]["email"], "a@example.com")
        self.assertEqual([c["body"] for c in body["comments"]], ["segredo-a"])
        self.assertEqual(len(body["answers"]), 1)
        self.assertEqual(len(body["guesses"]), 1)
        self.assertNotIn("segredo-b", r.content.decode())
        self.assertNotIn("b@example.com", r.content.decode())
        self.assertEqual(APIClient().get(API + "me/export").status_code, 401)

    def test_delete_account(self):
        Device.objects.create(user=self.a, push_token="t", platform="ios")
        RefreshToken.objects.create(user=self.a, token_hash="h", expires_at=timezone.now() + timedelta(days=1))
        self.assertEqual(self.ca.delete(API + "me").status_code, 202)
        self.a.refresh_from_db()
        self.assertIsNotNone(self.a.deleted_at)
        self.assertFalse(RefreshToken.objects.filter(user=self.a, revoked_at__isnull=True).exists())
        self.assertFalse(Device.objects.exists())
        self.assertEqual(self.ca.get(API + "me").status_code, 401)
        self.couple.refresh_from_db()
        self.assertIsNotNone(self.couple.purge_after)

    def test_purge(self):
        self.ca.delete(API + "me")
        call_command("purge_expired")
        self.assertTrue(User.objects.filter(pk=self.a.pk).exists())  # ainda dentro da retenção
        User.objects.filter(pk=self.a.pk).update(deleted_at=timezone.now() - timedelta(days=31))
        Couple.objects.update(purge_after=timezone.now() - timedelta(days=1))
        call_command("purge_expired")
        self.assertFalse(User.objects.filter(pk=self.a.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.b.pk).exists())
        for model in (Answer, Comment, Guess, Round, Couple, RoundResult):
            self.assertEqual(model.objects.count(), 0, model.__name__)

    def test_purge_unlinked_couple_only_when_due(self):
        self.couple.unlinked_at = timezone.now()
        self.couple.purge_after = timezone.now() + timedelta(days=5)
        self.couple.save()
        call_command("purge_expired")
        self.assertEqual(Couple.objects.count(), 1)
        Couple.objects.update(purge_after=timezone.now() - timedelta(seconds=1))
        call_command("purge_expired")
        self.assertEqual(Couple.objects.count(), 0)

    def test_push_payload_is_generic(self):
        Device.objects.create(user=self.a, push_token="t", platform="android")
        sent = []

        class Spy(notifications.PushSender):
            def send(self, device, payload):
                sent.append(payload)

        with mock.patch.object(notifications, "get_sender", Spy):
            self.assertEqual(notifications.notify_pending_step(self.a), 1)
        self.assertEqual(sent[0]["body"], "Tem uma etapa esperando por você.")
        text = str(sent[0]).lower()
        for word in ("pergunta", "resposta", "tema", "nível", "nivel", "segredo", "palpite"):
            self.assertNotIn(word, text)

    def test_push_failure_does_not_raise(self):
        Device.objects.create(user=self.a, push_token="t", platform="android")

        class Boom(notifications.PushSender):
            def send(self, device, payload):
                raise RuntimeError("down")

        with mock.patch.object(notifications, "get_sender", Boom):
            self.assertEqual(notifications.notify_pending_step(self.a), 0)

    def test_metrics_k_anonymity(self):
        admin = client_for(make_user("adm@example.com", "admin"))
        for _ in range(4):
            services_privacy.track_event("level_completed", 1, 1)
        for _ in range(5):
            services_privacy.track_event("level_started", 1, 1)
        items = admin.get(API + "admin/metrics").json()["items"]
        self.assertEqual(items, [{"event": "level_started", "track_id": 1, "level_number": 1, "count": 5}])
        self.assertEqual(MetricEvent.objects.get(event="level_completed").count, 4)
        self.assertNotIn("user", str(items))
        self.assertEqual(self.ca.get(API + "admin/metrics").status_code, 403)
        self.assertEqual(APIClient().get(API + "admin/metrics").status_code, 401)
