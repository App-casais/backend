from django.test import TestCase

from apps.core.models import CoupleReward, Question, RewardSuggestion, Round, RoundResult, Track, TrackEnrollment
from apps.core.seeds import seed_catalog_basics
from apps.core.tests.test_couple import client_for, link, make_user

API = "/api/v1"


def make_playable(track_id, levels=range(1, 11)):
    for n in levels:
        for pos in range(1, 8):
            Question.objects.create(question_id=f"q{track_id}-{n}-{pos}", model_id=track_id, level_number=n, position=pos, prompt="p",
                                    option_a="a", option_b="b", option_c="c", option_d="d", theme="t", intimacy_level=1)


class Base(TestCase):
    def setUp(self):
        seed_catalog_basics()
        self.a, self.b, self.c, self.d = (make_user(n) for n in ("ana", "bia", "cris", "dani"))
        self.couple = link(self.a, self.b)
        self.other = link(self.c, self.d)
        self.ca, self.cb, self.cc = client_for(self.a), client_for(self.b), client_for(self.c)
        make_playable(1)
        make_playable(2)


class EnrollmentTests(Base):
    def test_tracks_list(self):
        r = self.ca.get(f"{API}/tracks").json()
        self.assertEqual([(t["id"], t["playable"], t["levels_total"]) for t in r], [(1, True, 10), (2, True, 10), (3, False, 10)])

    def test_no_enrollment_404(self):
        self.assertEqual(self.ca.get(f"{API}/couples/me/enrollment").status_code, 404)
        self.assertEqual(self.ca.post(f"{API}/couples/me/enrollment/accept").status_code, 404)
        self.assertEqual(self.ca.post(f"{API}/couples/me/enrollment/decline").status_code, 404)
        self.assertEqual(self.ca.get(f"{API}/couples/me/levels").status_code, 404)

    def test_propose_accept(self):
        r = self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 2}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["enrollment"], {"track_id": 2, "status": "PENDING", "accepted_by": [str(self.a.id)], "proposed_by": str(self.a.id)})
        self.assertFalse(TrackEnrollment.objects.filter(status="ACTIVE").exists())
        self.assertEqual(self.cb.get(f"{API}/couples/me/enrollment").json()["status"], "PENDING")
        self.assertEqual(self.ca.post(f"{API}/couples/me/enrollment/accept").status_code, 403)
        r = self.cb.post(f"{API}/couples/me/enrollment/accept")
        self.assertEqual(r.status_code, 200)
        e = r.json()["enrollment"]
        self.assertEqual((e["status"], e["track_id"], sorted(e["accepted_by"])), ("ACTIVE", 2, sorted([str(self.a.id), str(self.b.id)])))
        self.assertEqual(self.ca.get(f"{API}/couples/me/enrollment").json()["status"], "ACTIVE")

    def test_invalid_and_conflicts(self):
        post = lambda body: self.ca.post(f"{API}/couples/me/enrollment", body, format="json")  # noqa: E731
        self.assertEqual(post({"track_id": 3}).status_code, 409)  # não jogável
        self.assertEqual(post({"track_id": 99}).status_code, 400)
        self.assertEqual(post({}).status_code, 400)
        post({"track_id": 1})
        self.cb.post(f"{API}/couples/me/enrollment/accept")
        self.assertEqual(post({"track_id": 1}).status_code, 409)  # já ativa

    def test_replace_pending_and_decline(self):
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 2}, format="json")
        self.assertEqual(TrackEnrollment.objects.filter(status="PENDING").count(), 1)
        self.assertEqual(self.ca.get(f"{API}/couples/me/enrollment").json()["track_id"], 2)
        self.assertEqual(self.cb.post(f"{API}/couples/me/enrollment/decline").status_code, 204)
        self.assertEqual(self.ca.get(f"{API}/couples/me/enrollment").status_code, 404)
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.assertEqual(self.ca.post(f"{API}/couples/me/enrollment/decline").status_code, 204)
        self.assertFalse(TrackEnrollment.objects.filter(status="PENDING").exists())

    def test_switch_archives_and_restarts(self):
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.cb.post(f"{API}/couples/me/enrollment/accept")
        first = TrackEnrollment.objects.get(status="ACTIVE")
        Round.objects.create(couple=self.couple, enrollment=first, level_number=1, state="CONCLUIDO", j1_user=self.a, j2_user=self.b)
        self.assertEqual(self.ca.get(f"{API}/couples/me/levels").json()[0]["status"], "DONE")
        # troca: ativa continua valendo até o aceite
        self.cb.post(f"{API}/couples/me/enrollment", {"track_id": 2}, format="json")
        e = self.ca.get(f"{API}/couples/me/enrollment").json()
        self.assertEqual((e["track_id"], e["status"], e["active_track_id"], e["proposed_by"]), (2, "PENDING", 1, str(self.b.id)))
        self.assertEqual(self.ca.get(f"{API}/couples/me/levels").json()[0]["status"], "DONE")
        self.assertEqual(self.ca.post(f"{API}/couples/me/enrollment/accept").status_code, 200)
        first.refresh_from_db()
        self.assertEqual(first.status, "ARCHIVED")
        self.assertIsNotNone(first.archived_at)
        self.assertEqual(first.rounds.count(), 1)
        levels = self.ca.get(f"{API}/couples/me/levels").json()
        self.assertEqual([lv["status"] for lv in levels], ["AVAILABLE"] + ["LOCKED"] * 9)
        # voltar à trilha antiga começa do zero
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.cb.post(f"{API}/couples/me/enrollment/accept")
        self.assertEqual([lv["status"] for lv in self.ca.get(f"{API}/couples/me/levels").json()], ["AVAILABLE"] + ["LOCKED"] * 9)

    def test_isolation(self):
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.assertEqual(self.cc.get(f"{API}/couples/me/enrollment").status_code, 404)
        self.assertEqual(self.cc.post(f"{API}/couples/me/enrollment/accept").status_code, 404)

    def test_requires_couple_and_user(self):
        e = client_for(make_user("solo"))
        self.assertEqual(e.get(f"{API}/couples/me/enrollment").status_code, 404)
        self.assertEqual(e.get(f"{API}/couples/me/rewards").status_code, 404)


class LevelTests(Base):
    def activate(self):
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.cb.post(f"{API}/couples/me/enrollment/accept")
        return TrackEnrollment.objects.get(status="ACTIVE")

    def test_statuses_and_scores(self):
        e = self.activate()
        r1 = Round.objects.create(couple=self.couple, enrollment=e, level_number=1, state="CONCLUIDO", j1_user=self.b, j2_user=self.a)
        RoundResult.objects.create(round=r1, score_j1=5, score_j2=3, winner="J1")
        r2 = Round.objects.create(couple=self.couple, enrollment=e, level_number=2, state="REVELACAO", j1_user=self.a, j2_user=self.b)
        levels = self.ca.get(f"{API}/couples/me/levels").json()
        self.assertEqual(len(levels), 10)
        self.assertEqual(levels[0], {"number": 1, "theme": "Nível 1", "status": "DONE", "round_id": str(r1.id), "my_score": 3, "partner_score": 5,
                                     "rounds": [{"round_number": 1, "round_id": str(r1.id), "state": "CONCLUIDO"}],
                                     "current_round_id": str(r1.id), "current_round_number": 1, "replay_available": False, "replay_status": "NONE"})
        self.assertEqual(levels[1]["status"], "IN_PROGRESS")
        self.assertEqual(levels[1]["round_id"], str(r2.id))
        self.assertNotIn("my_score", levels[1])
        self.assertEqual([lv["status"] for lv in levels[2:]], ["LOCKED"] * 8)
        mine = self.cb.get(f"{API}/couples/me/levels").json()[0]
        self.assertEqual((mine["my_score"], mine["partner_score"]), (5, 3))
        r2.state = "CONCLUIDO"
        r2.save()
        self.assertEqual(self.ca.get(f"{API}/couples/me/levels").json()[2]["status"], "AVAILABLE")

    def test_unplayable_level_locked(self):
        e = self.activate()
        Question.objects.filter(model_id=1, level_number=2, position=1).update(active=False)
        Round.objects.create(couple=self.couple, enrollment=e, level_number=1, state="CONCLUIDO", j1_user=self.a, j2_user=self.b)
        self.assertEqual(self.ca.get(f"{API}/couples/me/levels").json()[1]["status"], "LOCKED")

    def test_completed_track_all_done(self):
        e = self.activate()
        e.status = "COMPLETED"
        e.save()
        self.assertEqual(self.ca.get(f"{API}/couples/me/enrollment").json()["status"], "COMPLETED")
        self.assertEqual({lv["status"] for lv in self.ca.get(f"{API}/couples/me/levels").json()}, {"DONE"})

    def test_isolation(self):
        self.activate()
        self.assertEqual(self.cc.get(f"{API}/couples/me/levels").status_code, 404)


class RewardTests(Base):
    def setUp(self):
        super().setUp()
        # o prêmio pertence ao nível (trilha) ativo
        self.ca.post(f"{API}/couples/me/enrollment", {"track_id": 1}, format="json")
        self.cb.post(f"{API}/couples/me/enrollment/accept")

    def propose(self, client, body):
        return client.post(f"{API}/couples/me/rewards", {"level_number": 1, **body}, format="json")

    def test_suggestions(self):
        self.assertEqual(RewardSuggestion.objects.count(), 120)
        r = self.ca.get(f"{API}/reward-suggestions").json()
        self.assertEqual(len(r), 40)  # só do nível ativo (1): 10 fases x 4
        self.assertEqual(set(r[0]), {"id", "code", "title", "description", "track_id", "level_number"})
        r = self.ca.get(f"{API}/reward-suggestions?level_number=1").json()
        self.assertEqual([s["code"] for s in r], ["M1-F01-P1", "M1-F01-P2", "M1-F01-P3", "M1-F01-P4"])
        self.assertEqual((r[0]["title"], r[0]["description"]), ("Escolha do encontro", "Escolher o lugar ou formato do próximo programa a dois"))
        # cada fase e cada nível têm sugestões diferentes
        f2 = self.ca.get(f"{API}/reward-suggestions?level_number=2").json()
        n3 = self.ca.get(f"{API}/reward-suggestions?track_id=3&level_number=1").json()
        self.assertEqual([s["code"] for s in n3], ["M3-F01-P1", "M3-F01-P2", "M3-F01-P3", "M3-F01-P4"])
        self.assertFalse({s["title"] for s in r} & {s["title"] for s in f2})
        self.assertEqual(self.ca.get(f"{API}/reward-suggestions?level_number=x").status_code, 400)
        self.assertEqual(self.cc.get(f"{API}/reward-suggestions").json(), [])  # casal sem nível ativo

    def test_propose_accept_remove(self):
        r = self.propose(self.ca, {"title": "  Jantar  "})
        self.assertEqual(r.status_code, 201)
        body = r.json()
        self.assertEqual({k: body[k] for k in ("title", "status", "proposed_by", "accepted_by")},
                         {"title": "Jantar", "status": "PROPOSED", "proposed_by": str(self.a.id), "accepted_by": [str(self.a.id)]})
        rid = body["id"]
        self.assertEqual(self.ca.post(f"{API}/couples/me/rewards/{rid}/accept").status_code, 409)
        r = self.cb.post(f"{API}/couples/me/rewards/{rid}/accept")
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json()["reward"]["status"], len(r.json()["reward"]["accepted_by"])), ("ACCEPTED", 2))
        self.assertEqual(self.cb.post(f"{API}/couples/me/rewards/{rid}/accept").status_code, 409)
        self.assertEqual(len(self.cb.get(f"{API}/couples/me/rewards").json()), 1)
        self.assertEqual(self.cb.delete(f"{API}/couples/me/rewards/{rid}").status_code, 204)
        self.assertEqual(CoupleReward.objects.get().status, "REMOVED")
        self.assertEqual(self.ca.get(f"{API}/couples/me/rewards").json(), [])
        self.assertEqual(self.ca.delete(f"{API}/couples/me/rewards/{rid}").status_code, 404)

    def test_from_suggestion(self):
        s = RewardSuggestion.objects.get(code="M1-F01-P2")
        r = self.propose(self.ca, {"suggestion_id": str(s.id)})
        self.assertEqual((r.status_code, r.json()["title"]), (201, s.title))
        # sugestão de outra fase ou de outro nível não vale para a fase 1 do nível 1
        for code in ("M1-F02-P1", "M2-F01-P1"):
            other = RewardSuggestion.objects.get(code=code)
            self.assertEqual(self.propose(self.ca, {"suggestion_id": str(other.id)}).status_code, 400, code)
        self.assertEqual(self.propose(self.ca, {"suggestion_id": "00000000-0000-0000-0000-000000000000"}).status_code, 404)
        self.assertEqual(self.propose(self.ca, {"suggestion_id": "abc"}).status_code, 404)

    def test_invalid_titles(self):
        for body in ({}, {"title": ""}, {"title": "   "}, {"title": "a<b>"}, {"title": "x" * 121}, {"title": 5}):
            self.assertEqual(self.propose(self.ca, body).status_code, 400, body)
        self.assertEqual(self.propose(self.ca, {"title": "x" * 120}).status_code, 201)

    def test_isolation(self):
        rid = self.propose(self.ca, {"title": "Jantar"}).json()["id"]
        self.assertEqual(self.cc.get(f"{API}/couples/me/rewards").json(), [])
        self.assertEqual(client_for(self.d).post(f"{API}/couples/me/rewards/{rid}/accept").status_code, 404)
        self.assertEqual(self.cc.delete(f"{API}/couples/me/rewards/{rid}").status_code, 404)
        self.assertEqual(self.cc.post(f"{API}/couples/me/rewards/not-a-uuid/accept").status_code, 404)
        self.assertEqual(CoupleReward.objects.get().status, "PROPOSED")
