from datetime import date, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import domain, security
from apps.core.models import (Answer, ConnectionReport, Couple, CoupleMember, CoupleReward, Guess, Level, Question,
                              Reflection, Round, RoundResult, RewardChoice, Track, TrackEnrollment, User)
from apps.core.services_progression import on_round_concluded

FORBIDDEN = ["compatibilidade", "saúde do", "qualidade do relacionamento", "diagnóstico"]


def make_user(name):
    return User.objects.create(email=f"{name}@example.com", password_hash=security.hash_password("x" * 12), display_name=name,
                               birth_date=date(1990, 1, 1), terms_accepted_at=timezone.now())


def make_couple(a, b):
    couple = Couple.objects.create()
    for u in (a, b):
        CoupleMember.objects.create(couple=couple, user=u)
    return couple


class Base(TestCase):
    def setUp(self):
        self.ana, self.bob = make_user("ana"), make_user("bob")
        self.couple = make_couple(self.ana, self.bob)
        self.track = Track.objects.create(id=1, name="T", profile="p")
        for n in range(1, 11):
            Level.objects.create(track=self.track, number=n, theme=f"Tema {n}")
        self.enrollment = TrackEnrollment.objects.create(couple=self.couple, track=self.track, status="ACTIVE", proposed_by=self.ana)
        self.client = APIClient()
        self.auth(self.ana)

    def auth(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")

    def concluded_round(self, level, score_j1=5, score_j2=3, winner="J1", questions=0, mark_prefix=""):
        r = Round.objects.create(couple=self.couple, enrollment=self.enrollment, level_number=level, state="CONCLUIDO",
                                 j1_user=self.ana, j2_user=self.bob, closed_at=timezone.now() + timedelta(minutes=level))
        RoundResult.objects.create(round=r, score_j1=score_j1, score_j2=score_j2, winner=winner)
        return r

    def add_question(self, r, pos, theme, ana_guess_hit=True, withdrawn=False, mark=None):
        q = Question.objects.create(question_id=f"q{r.level_number}-{pos}", model_id=1, level_number=r.level_number, position=pos,
                                    prompt=f"Pergunta {r.level_number}-{pos}", option_a="a", option_b="b", option_c="c", option_d="d",
                                    theme=theme, intimacy_level=1)
        now = timezone.now()
        Answer.objects.create(round=r, user=self.bob, question=q, content_version=1, selected_option="A", submitted_at=now,
                              withdrawn_at=now if withdrawn else None)
        Answer.objects.create(round=r, user=self.ana, question=q, content_version=1, selected_option="B", submitted_at=now)
        Guess.objects.create(round=r, guesser_user=self.ana, question=q, guessed_option="A" if ana_guess_hit else "C", submitted_at=now)
        if mark:
            Reflection.objects.create(round=r, user=self.ana, question=q, mark=mark)
            Reflection.objects.create(round=r, user=self.bob, question=q, mark="SURPRISED")
        return q


class DomainTests(TestCase):
    def test_is_countable(self):
        class A:
            def __init__(self, s, w): self.submitted_at, self.withdrawn_at = s, w
        self.assertTrue(domain.is_countable(A(1, None)))
        self.assertFalse(domain.is_countable(A(1, 1)))
        self.assertFalse(domain.is_countable(A(None, None)))
        self.assertFalse(domain.is_countable(None))

    def test_build_report_empty_and_values(self):
        self.assertEqual(domain.build_report([])["totals"], {"correct": 0, "total": 0, "percent": 0})
        rows = [{"question_id": "a", "prompt": "p", "theme": "X", "correct": True, "mark": "SURPRISED"},
                {"question_id": "b", "prompt": "q", "theme": "X", "correct": False, "mark": "WANT_TO_TALK"},
                {"question_id": "c", "prompt": "r", "theme": "Y", "correct": False, "mark": None}]
        rep = domain.build_report(rows)
        self.assertEqual(rep["totals"], {"correct": 1, "total": 3, "percent": 33.3})
        self.assertEqual(rep["by_theme"], [{"theme": "X", "correct": 1, "total": 2}, {"theme": "Y", "correct": 0, "total": 1}])
        self.assertEqual([s["question_id"] for s in rep["surprises"]], ["a"])
        self.assertEqual([s["question_id"] for s in rep["want_to_talk"]], ["b"])
        text = " ".join(rep["suggestions"] + [rep["note"]]).lower()
        for word in FORBIDDEN:
            self.assertNotIn(word, text)


class CompletionTests(Base):
    def test_completes_on_level_10_idempotent(self):
        for n in range(1, 10):
            r = self.concluded_round(n)
            on_round_concluded(r)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, "ACTIVE")
        self.assertFalse(ConnectionReport.objects.exists())
        r10 = self.concluded_round(10)
        on_round_concluded(r10)
        on_round_concluded(r10)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, "COMPLETED")
        self.assertEqual(ConnectionReport.objects.count(), 1)


class ReportTests(Base):
    def finish(self):
        r1 = self.concluded_round(1)
        self.q1 = self.add_question(r1, 1, "Rotina", True, mark="SURPRISED")
        self.q2 = self.add_question(r1, 2, "Rotina", False, mark="WANT_TO_TALK")
        self.q3 = self.add_question(r1, 3, "Sonhos", False)
        self.r1 = r1
        for n in range(2, 11):
            self.concluded_round(n)
        on_round_concluded(Round.objects.get(enrollment=self.enrollment, level_number=10))

    def test_404_then_200(self):
        self.assertEqual(self.client.get("/api/v1/couples/me/tracks/1/report").status_code, 404)
        self.finish()
        body = self.client.get("/api/v1/couples/me/tracks/1/report").json()
        self.assertEqual(body["totals"], {"correct": 1, "total": 3, "percent": 33.3})
        self.assertEqual(body["by_theme"], [{"theme": "Rotina", "correct": 1, "total": 2}, {"theme": "Sonhos", "correct": 0, "total": 1}])
        self.assertEqual(body["surprises"], [{"question_id": "q1-1", "prompt": "Pergunta 1-1"}])
        self.assertEqual(body["want_to_talk"], [{"question_id": "q1-2", "prompt": "Pergunta 1-2"}])
        self.assertTrue(body["suggestions"])

    def test_withdrawn_excluded_and_score_unchanged(self):
        self.finish()
        Answer.objects.filter(question=self.q2, user=self.bob).update(withdrawn_at=timezone.now())
        body = self.client.get("/api/v1/couples/me/tracks/1/report").json()
        self.assertEqual(body["totals"], {"correct": 1, "total": 2, "percent": 50.0})
        self.assertEqual(body["want_to_talk"], [])
        self.assertEqual(RoundResult.objects.get(round=self.r1).score_j1, 5)

    def test_reflections_are_own_only_and_isolation(self):
        self.finish()
        self.auth(self.bob)
        body = self.client.get("/api/v1/couples/me/tracks/1/report").json()
        self.assertEqual(body["totals"]["total"], 0)  # bob não tem palpites
        self.assertEqual(body["want_to_talk"], [])
        eve, dan = make_user("eve"), make_user("dan")
        make_couple(eve, dan)
        self.auth(eve)
        self.assertEqual(self.client.get("/api/v1/couples/me/tracks/1/report").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/couples/me/history").json(), {"items": [], "next_cursor": None})


class HistoryTests(Base):
    def test_items_perspective_and_pagination(self):
        reward = CoupleReward.objects.create(couple=self.couple, title="Jantar", proposed_by=self.ana, status="ACCEPTED")
        r1 = self.concluded_round(1, 5, 3, "J1")
        self.concluded_round(2, 2, 4, "J2")
        self.concluded_round(3, 4, 4, "TIE")
        Round.objects.create(couple=self.couple, enrollment=self.enrollment, level_number=4, j1_user=self.ana, j2_user=self.bob)
        RewardChoice.objects.create(round=r1, couple_reward=reward, proposed_by=self.ana)
        self.add_question(r1, 1, "Rotina", withdrawn=True)
        page = self.client.get("/api/v1/couples/me/history?limit=2").json()
        self.assertEqual([i["level_number"] for i in page["items"]], [3, 2])
        self.assertEqual([i["winner"] for i in page["items"]], ["TIE", "PARTNER"])
        self.assertIsNotNone(page["next_cursor"])
        page2 = self.client.get(f"/api/v1/couples/me/history?limit=2&cursor={page['next_cursor']}").json()
        item = page2["items"][0]
        self.assertEqual((item["level_number"], item["my_score"], item["partner_score"], item["winner"], item["reward_title"], item["theme"]),
                         (1, 5, 3, "ME", "Jantar", "Tema 1"))
        self.assertIsNone(page2["next_cursor"])
        self.assertNotIn("Pergunta", str(page2))
        self.auth(self.bob)
        bob = self.client.get("/api/v1/couples/me/history").json()["items"]
        self.assertEqual([i["winner"] for i in bob], ["TIE", "ME", "PARTNER"])
        self.assertEqual(self.client.get("/api/v1/couples/me/history?limit=x").status_code, 400)
