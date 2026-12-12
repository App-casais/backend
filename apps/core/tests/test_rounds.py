from datetime import date
from threading import Thread

from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import security
from apps.core.models import (Answer, Comment, Couple, CoupleMember, CoupleReward, Level, Question, RewardChoice,
                              Round, RoundResult, Track, TrackEnrollment, User)

SECRET = "segredo-do-parceiro"


def make_user(name):
    return User.objects.create(email=f"{name}@example.com", password_hash=security.hash_password("safe-password-123"),
                               display_name=name, birth_date=date(1990, 1, 1), terms_accepted_at=timezone.now())


def client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")
    return c


def make_world(rewards=True, levels=2):
    track = Track.objects.create(id=90, name="T", profile="p")
    for n in range(1, levels + 1):
        Level.objects.create(track=track, number=n, theme=f"Tema {n}")
        for pos in range(1, 8):
            Question.objects.create(question_id=f"T-{n}-{pos}", model_id=90, level_number=n, position=pos, prompt=f"P{n}.{pos}",
                                    option_a="a", option_b="b", option_c="c", option_d="d", theme="t", intimacy_level=1)
    a, b = make_user("ana"), make_user("beto")
    couple = Couple.objects.create()
    for u in (a, b):
        CoupleMember.objects.create(couple=couple, user=u)
    TrackEnrollment.objects.create(couple=couple, track=track, status="ACTIVE", proposed_by=a, accepted_by_user_ids=[str(a.id), str(b.id)])
    if rewards:
        for who, title in ((a, "Jantar"), (b, "Cinema")):  # uma sugestão de cada um para a fase 1
            CoupleReward.objects.create(couple=couple, title=title, proposed_by=who, status="ACCEPTED", level_number=1, track_id=90)
    return a, b, couple


class RoundBase(TestCase):
    def setUp(self):
        self.a, self.b, self.couple = make_world()
        self.ca, self.cb = client_for(self.a), client_for(self.b)

    def create(self):
        r = self.ca.post("/api/v1/levels/1/rounds")
        self.assertEqual(r.status_code, 201, r.content)
        self.rid = r.json()["round"]["id"]
        return self.rid

    def url(self, path):
        return f"/api/v1/rounds/{self.rid}/{path}"

    def answer_all(self, client, option="A"):
        for pos in range(1, 8):
            r = client.put(self.url(f"my-answers/T-1-{pos}"), {"selected_option": option, "needs_context": False, "share_comment": False}, format="json")
            self.assertEqual(r.status_code, 200, r.content)
        return client.post(self.url("my-answers/submit"))

    def guess_all(self, client, option="A"):
        for pos in range(1, 8):
            self.assertEqual(client.put(self.url(f"my-guesses/T-1-{pos}"), {"guessed_option": option}, format="json").status_code, 200)
        return client.post(self.url("my-guesses/submit"))


class RoundFlowTests(RoundBase):
    def test_full_flow_until_reveal(self):
        self.create()
        r = self.ca.get(f"/api/v1/rounds/{self.rid}").json()
        self.assertEqual((r["state"], r["my_role"], r["theme"]), ("RESPOSTAS_J1", "J1", "Tema 1"))
        self.assertEqual(self.cb.get(f"/api/v1/rounds/{self.rid}").json()["my_role"], "J2")
        self.assertEqual(self.cb.get(self.url("step")).json()["action"], "WAIT")
        self.assertEqual(self.cb.get(self.url("step")).json()["questions"], [])
        step = self.ca.get(self.url("step")).json()
        self.assertEqual((step["action"], len(step["questions"]), step["progress"]), ("ANSWER", 7, {"done": 0, "total": 7}))
        self.assertEqual(self.answer_all(self.ca, "B").json(), {"state": "PALPITE_J2"})
        self.assertEqual(self.ca.get(self.url("step")).json()["action"], "WAIT")
        self.assertEqual(self.cb.get(self.url("step")).json()["action"], "GUESS")
        out = self.guess_all(self.cb, "B").json()
        self.assertEqual(out, {"state": "RESPOSTAS_J2", "partial_score": 7})
        self.assertEqual(self.cb.get(self.url("step")).json()["action"], "ANSWER")
        self.assertEqual(self.answer_all(self.cb, "C").json()["state"], "PALPITE_J1")
        self.assertEqual(self.guess_all(self.ca, "A").json(), {"state": "REVELACAO", "partial_score": 0})
        for c in (self.ca, self.cb):
            self.assertEqual(c.get(self.url("step")).json()["action"], "REVEAL")
        self.assertEqual(self.ca.get(self.url("step")).json()["partial_score"], 0)

    def test_resubmit_is_idempotent(self):
        self.create()
        self.answer_all(self.ca)
        again = self.ca.post(self.url("my-answers/submit"))
        self.assertEqual(again.json(), {"state": "PALPITE_J2"})
        self.assertEqual(Round.objects.get(id=self.rid).state, "PALPITE_J2")

    def test_invalid_states(self):
        self.create()
        put = lambda c, p, body: c.put(self.url(p), body, format="json")
        self.assertEqual(put(self.cb, "my-answers/T-1-1", {"selected_option": "A"}).status_code, 409)
        self.assertEqual(put(self.ca, "my-guesses/T-1-1", {"guessed_option": "A"}).status_code, 409)
        r = self.cb.post(self.url("my-answers/submit"))
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "round_state_invalid"))
        self.assertEqual(self.ca.post(self.url("my-guesses/submit")).status_code, 409)

    def test_submit_requires_seven_and_blocks_edit(self):
        self.create()
        self.ca.put(self.url("my-answers/T-1-1"), {"selected_option": "A"}, format="json")
        r = self.ca.post(self.url("my-answers/submit"))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Round.objects.get(id=self.rid).state, "RESPOSTAS_J1")
        self.answer_all(self.ca)
        r = self.ca.put(self.url("my-answers/T-1-1"), {"selected_option": "D"}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Answer.objects.get(round_id=self.rid, question_id="T-1-1").selected_option, "A")
        self.cb.put(self.url("my-guesses/T-1-1"), {"guessed_option": "A"}, format="json")
        self.assertEqual(self.cb.post(self.url("my-guesses/submit")).status_code, 400)
        self.guess_all(self.cb)
        self.assertEqual(self.cb.put(self.url("my-guesses/T-1-1"), {"guessed_option": "B"}, format="json").status_code, 409)

    def test_validation(self):
        self.create()
        put = lambda body, q="T-1-1": self.ca.put(self.url(f"my-answers/{q}"), body, format="json").status_code
        self.assertEqual(put({"selected_option": "E"}), 400)
        self.assertEqual(put({"selected_option": "A", "comment": "x" * 501}), 400)
        self.assertEqual(put({"selected_option": "A", "comment": "x" * 500}), 200)
        self.assertEqual(put({"selected_option": "A"}, "NOPE"), 404)


class RoundCreationTests(RoundBase):
    def test_rewards_required(self):
        CoupleReward.objects.all().delete()
        r = self.ca.post("/api/v1/levels/1/rounds")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "rewards_required"))
        CoupleReward.objects.create(couple=self.couple, title="x", proposed_by=self.a, status="PROPOSED", level_number=1, track_id=90)
        self.assertEqual(self.ca.post("/api/v1/levels/1/rounds").status_code, 409)  # só um sugeriu
        CoupleReward.objects.create(couple=self.couple, title="y", proposed_by=self.b, status="PROPOSED", level_number=1, track_id=90)
        self.assertEqual(self.ca.post("/api/v1/levels/1/rounds").status_code, 201)  # os dois sugeriram

    def test_one_round_per_level_and_locked_level(self):
        self.create()
        self.assertEqual(self.ca.post("/api/v1/levels/1/rounds").status_code, 409)
        r = self.ca.post("/api/v1/levels/2/rounds")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "level_locked"))
        Round.objects.filter(id=self.rid).update(state="CONCLUIDO")
        for who in (self.a, self.b):
            CoupleReward.objects.create(couple=self.couple, title="Fase 2", proposed_by=who, status="ACCEPTED", level_number=2, track_id=90)
        self.assertEqual(self.cb.post("/api/v1/levels/2/rounds").json()["round"]["my_role"], "J1")
        self.assertEqual(self.ca.post("/api/v1/levels/3/rounds").status_code, 404)

    def finish_track(self):
        """Conclui os demais níveis da trilha de teste (make_world cria 2 níveis)."""
        enrollment = TrackEnrollment.objects.get(status="ACTIVE")
        for n in range(2, 3):
            Round.objects.get_or_create(enrollment=enrollment, level_number=n, round_number=1, defaults={
                "couple": self.couple, "state": "CONCLUIDO", "j1_user": self.a, "j2_user": self.b})

    def add_round2_questions(self):
        for pos in range(1, 8):
            Question.objects.create(question_id=f"T-1-R2-{pos}", model_id=90, level_number=1, round_number=2, position=pos,
                                    prompt=f"R2 P{pos}", option_a="a", option_b="b", option_c="c", option_d="d", theme="t", intimacy_level=1)

    def test_second_round_needs_both_partners_to_agree(self):
        self.add_round2_questions()
        self.create()
        replay = "/api/v1/levels/1/replay"
        self.assertEqual(self.ca.post(replay).status_code, 409)  # 1ª rodada ainda não concluída
        Round.objects.filter(id=self.rid).update(state="CONCLUIDO")
        # com o nível 1 concluído mas a trilha não, ainda não dá para repetir
        r = self.ca.post(replay)
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "replay_not_available"))
        self.assertFalse(self.ca.get("/api/v1/couples/me/levels").json()[0]["replay_available"])
        self.finish_track()
        levels = self.ca.get("/api/v1/couples/me/levels").json()
        self.assertEqual((levels[0]["replay_available"], levels[0]["replay_status"]), (True, "NONE"))
        # abrir direto pela rota de rodada não vale sem aceite
        r = self.ca.post("/api/v1/levels/1/rounds")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "replay_not_agreed"))
        # Ana pede: fica pendente (e repetir o pedido não aceita por ela mesma)
        for _ in range(2):
            r = self.ca.post(replay)
            self.assertEqual((r.status_code, r.json()["replay_status"]), (202, "REQUESTED_BY_ME"))
        self.assertEqual(Round.objects.filter(round_number=2).count(), 0)
        self.assertEqual(self.cb.get("/api/v1/couples/me/levels").json()[0]["replay_status"], "REQUESTED_BY_PARTNER")
        # Beto aceita: nasce a rodada 2, com Ana (quem pediu) como J1
        r = self.cb.post(replay)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()["round"]["round_number"], r.json()["round"]["my_role"]), (2, "J2"))
        self.rid = r.json()["round"]["id"]
        self.assertEqual(self.ca.get(self.url("step")).json()["questions"][0]["prompt"], "R2 P1")
        self.assertEqual(self.ca.post(replay).status_code, 409)
        Round.objects.filter(id=self.rid).update(state="CONCLUIDO")
        self.assertEqual(self.ca.post(replay).status_code, 409)
        self.assertFalse(self.ca.get("/api/v1/couples/me/levels").json()[0]["replay_available"])

    def test_replay_can_be_declined_and_needs_questions(self):
        self.create()
        Round.objects.filter(id=self.rid).update(state="CONCLUIDO")
        self.finish_track()
        r = self.ca.post("/api/v1/levels/1/replay")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "level_not_playable"))
        self.add_round2_questions()
        self.ca.post("/api/v1/levels/1/replay")
        self.assertEqual(self.cb.delete("/api/v1/levels/1/replay").status_code, 204)
        self.assertEqual(self.cb.delete("/api/v1/levels/1/replay").status_code, 404)
        self.assertEqual(self.ca.get("/api/v1/couples/me/levels").json()[0]["replay_status"], "NONE")

    def test_requires_active_enrollment_and_playable_level(self):
        Question.objects.filter(question_id="T-1-7").update(active=False)
        r = self.ca.post("/api/v1/levels/1/rounds")
        self.assertEqual(r.json()["error"]["code"], "level_not_playable")
        TrackEnrollment.objects.update(status="PENDING")
        self.assertEqual(self.ca.post("/api/v1/levels/1/rounds").json()["error"]["code"], "enrollment_required")

    def test_questions_frozen(self):
        self.create()
        Question.objects.filter(question_id="T-1-1").update(prompt="mudou", option_a="nova", content_version=2)
        q = self.ca.get(self.url("step")).json()["questions"][0]
        self.assertEqual((q["prompt"], q["options"]["A"], q["content_version"]), ("P1.1", "a", 1))

    def test_foreign_couple_gets_404(self):
        self.create()
        d = make_user("carla")
        other = Couple.objects.create()
        CoupleMember.objects.create(couple=other, user=d)
        stranger = client_for(d)
        for method, path in (("get", ""), ("get", "step"), ("post", "my-answers/submit"), ("put", "my-answers/T-1-1")):
            r = getattr(stranger, method)(f"/api/v1/rounds/{self.rid}/{path}".rstrip("/"))
            self.assertEqual(r.status_code, 404, path)
        self.assertEqual(client_for(make_user("sem_casal")).get(f"/api/v1/rounds/{self.rid}").status_code, 404)


class RoundPrivacyTests(RoundBase):
    def test_draft_persists_and_comment_encrypted(self):
        self.create()
        body = {"selected_option": "C", "comment": SECRET, "needs_context": True, "share_comment": True}
        self.ca.put(self.url("my-answers/T-1-1"), body, format="json")
        self.ca.put(self.url("my-answers/T-1-1"), body | {"selected_option": "D"}, format="json")
        draft = self.ca.get(self.url("step")).json()["questions"][0]["draft"]
        self.assertEqual(draft, {"selected_option": "D", "comment": SECRET, "needs_context": True, "share_comment": True})
        self.assertEqual(self.ca.get(self.url("step")).json()["progress"]["done"], 1)
        raw = bytes(Comment.objects.get().body_encrypted)
        self.assertNotIn(SECRET.encode(), raw)
        self.assertEqual(Comment.objects.count(), 1)
        self.ca.put(self.url("my-answers/T-1-1"), {"selected_option": "D"}, format="json")
        self.assertEqual(Comment.objects.count(), 0)

    def test_partner_answers_never_leak(self):
        self.create()
        self.ca.put(self.url("my-answers/T-1-1"), {"selected_option": "C", "comment": SECRET}, format="json")
        self.answer_all(self.ca, "C")
        self.cb.put(self.url("my-guesses/T-1-1"), {"guessed_option": "A"}, format="json")
        responses = [self.cb.get(f"/api/v1/rounds/{self.rid}"), self.cb.get(self.url("step")),
                     self.cb.put(self.url("my-answers/T-1-1"), {"selected_option": "A"}, format="json"),
                     self.cb.post(self.url("my-guesses/submit"))]
        for r in responses:
            self.assertNotIn(SECRET, r.content.decode())
            self.assertNotIn("selected_option", r.content.decode().replace('"draft": null', ""))
        step = self.cb.get(self.url("step")).json()
        self.assertEqual(step["questions"][0]["draft"], {"guessed_option": "A"})
        self.assertIsNone(step["partial_score"])
        self.assertTrue(all(set(q) == {"question_id", "content_version", "position", "prompt", "options", "draft"} for q in step["questions"]))

    def test_partial_score_only_to_guesser(self):
        self.create()
        self.answer_all(self.ca, "B")
        self.guess_all(self.cb, "B")
        self.assertEqual(self.cb.get(self.url("step")).json()["partial_score"], 7)
        self.assertIsNone(self.ca.get(self.url("step")).json()["partial_score"])


class RoundPremiacaoTests(RoundBase):
    def test_reward_stage_actions(self):
        self.create()
        Round.objects.filter(id=self.rid).update(state="PREMIACAO")
        RoundResult.objects.create(round_id=self.rid, score_j1=5, score_j2=3, winner="J1")
        act = lambda c: c.get(self.url("step")).json()["action"]
        self.assertEqual((act(self.ca), act(self.cb)), ("CHOOSE_REWARD", "WAIT"))
        RoundResult.objects.update(winner="TIE")
        self.assertEqual((act(self.ca), act(self.cb)), ("CHOOSE_REWARD", "CHOOSE_REWARD"))
        choice = RewardChoice.objects.create(round_id=self.rid, couple_reward=CoupleReward.objects.filter(proposed_by=self.a).get(), proposed_by=self.a)
        self.assertEqual((act(self.ca), act(self.cb)), ("WAIT", "CONFIRM_REWARD"))
        self.assertEqual(self.ca.get(f"/api/v1/rounds/{self.rid}").json()["reward_title"], "Jantar")
        Round.objects.filter(id=self.rid).update(state="CONCLUIDO")
        self.assertEqual((act(self.ca), act(self.cb)), ("DONE", "DONE"))


class RoundConcurrencyTests(TransactionTestCase):
    def test_simultaneous_submits_advance_once(self):
        a, b, _ = make_world()
        ca = client_for(a)
        rid = ca.post("/api/v1/levels/1/rounds").json()["round"]["id"]
        for pos in range(1, 8):
            ca.put(f"/api/v1/rounds/{rid}/my-answers/T-1-{pos}", {"selected_option": "A"}, format="json")
        results = []

        def go():
            try:
                results.append(client_for(a).post(f"/api/v1/rounds/{rid}/my-answers/submit").json())
            finally:
                connection.close()
        threads = [Thread(target=go) for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(results, [{"state": "PALPITE_J2"}] * 4)
        self.assertEqual(Round.objects.get(id=rid).state, "PALPITE_J2")
