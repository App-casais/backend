from django.test import TestCase
from rest_framework.test import APIClient

from apps.core import crypto, security, services_reveal
from apps.core.models import (Answer, Comment, Couple, CoupleMember, CoupleReward, Guess, Level, Question, Reflection, RevealSeen,
                              RewardChoice, Round, RoundQuestion, RoundResult, Track, TrackEnrollment, User)

QIDS = [f"T-{i}" for i in range(1, 8)]


def make_user(email, role="user"):
    return User.objects.create(email=email, password_hash=security.hash_password("safe-password-123"), display_name=email[:3],
                               birth_date="1990-01-01", terms_accepted_at="2026-01-01T00:00:00Z", role=role)


class RevealBase(TestCase):
    def setUp(self):
        self.a, self.b, self.c = make_user("a@x.com"), make_user("b@x.com"), make_user("c@x.com")
        self.couple = Couple.objects.create()
        for u in (self.a, self.b):
            CoupleMember.objects.create(couple=self.couple, user=u)
        other = Couple.objects.create()
        CoupleMember.objects.create(couple=other, user=self.c)
        track = Track.objects.create(id=2, name="T", profile="p")
        Level.objects.create(track=track, number=1, theme="t")
        enr = TrackEnrollment.objects.create(couple=self.couple, track=track, status="ACTIVE", proposed_by=self.a)
        self.round = Round.objects.create(couple=self.couple, enrollment=enr, level_number=1, state="REVELACAO",
                                          j1_user=self.a, j2_user=self.b)
        for i, qid in enumerate(QIDS, 1):
            q = Question.objects.create(question_id=qid, model_id=2, level_number=1, position=i, prompt=f"P{i}", option_a="a",
                                        option_b="b", option_c="c", option_d="d", theme="comunicação", intimacy_level=1)
            RoundQuestion.objects.create(round=self.round, question=q, content_version=1, position=i)
        self.reward = CoupleReward.objects.create(couple=self.couple, title="Jantar", proposed_by=self.a, status="ACCEPTED", level_number=1, track_id=2)

    def fill(self, a_correct, b_correct):
        """Ambos respondem A; palpites certos (A) ou errados (B) nas primeiras N perguntas."""
        for qid in QIDS:
            for u in (self.a, self.b):
                Answer.objects.create(round=self.round, user=u, question_id=qid, content_version=1, selected_option="A")
        for guesser, n in ((self.a, a_correct), (self.b, b_correct)):
            for i, qid in enumerate(QIDS):
                Guess.objects.create(round=self.round, guesser_user=guesser, question_id=qid, guessed_option="A" if i < n else "B")

    def api(self, user):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")
        return client

    def url(self, suffix=""):
        return f"/api/v1/rounds/{self.round.id}/{suffix}".rstrip("/")

    def comment(self, user, text, share):
        ans = Answer.objects.get(round=self.round, user=user, question_id="T-1")
        Comment.objects.create(answer=ans, body_encrypted=crypto.encrypt(text), share_with_partner=share)


class ScoringTests(RevealBase):
    def test_scores_and_winner(self):
        for ca, cb, w in ((7, 0, "J1"), (0, 7, "J2"), (4, 4, "TIE"), (0, 0, "TIE")):
            Answer.objects.all().delete(); Guess.objects.all().delete(); RoundResult.objects.all().delete()
            self.fill(ca, cb)
            r = services_reveal.compute_result(self.round)
            self.assertEqual((r.score_j1, r.score_j2, r.winner), (ca, cb, w))

    def test_compute_result_is_idempotent_and_immutable(self):
        self.fill(5, 3)
        first = services_reveal.compute_result(self.round)
        Guess.objects.filter(guesser_user=self.a).update(guessed_option="B")
        again = services_reveal.compute_result(self.round)
        self.assertEqual((again.score_j1, again.score_j2, again.computed_at), (5, 3, first.computed_at))
        self.assertEqual(RoundResult.objects.count(), 1)


class RevealTests(RevealBase):
    def test_reveal_requires_state(self):
        self.round.state = "PALPITE_J1"; self.round.save()
        r = self.api(self.a).get(self.url("reveal"))
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "round_state_invalid"))

    def test_reveal_both_points_of_view_and_defensive_result(self):
        self.fill(5, 3)
        self.assertFalse(RoundResult.objects.exists())
        ra = self.api(self.a).get(self.url("reveal")).json()
        rb = self.api(self.b).get(self.url("reveal")).json()
        self.assertEqual(ra["scores"], {"me": 5, "partner": 3, "winner": "ME"})
        self.assertEqual(rb["scores"], {"me": 3, "partner": 5, "winner": "PARTNER"})
        self.assertEqual(len(ra["items"]), 7)
        item = ra["items"][0]
        self.assertTrue(item["my_guess_correct"] and item["partner_guess_correct"])
        self.assertEqual(item["partner_answer"], "A")
        self.assertFalse(ra["items"][6]["my_guess_correct"])
        self.assertTrue(item["conversation_suggestion"])
        self.assertFalse(item["my_withdrawn"])

    def test_comment_privacy(self):
        self.fill(7, 7)
        self.comment(self.a, "segredo", False)
        self.assertEqual(self.api(self.b).get(self.url("reveal")).json()["items"][0]["partner_comment"], None)
        self.assertEqual(self.api(self.a).get(self.url("reveal")).json()["items"][0]["my_comment"], "segredo")
        r = self.api(self.a).patch(self.url("answers/T-1/sharing"), {"share_comment": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.api(self.b).get(self.url("reveal")).json()["items"][0]["partner_comment"], "segredo")
        self.assertTrue(self.api(self.a).get(self.url("reveal")).json()["items"][0]["my_share_comment"])

    def test_withdrawal_keeps_score_hides_for_partner_and_is_irreversible(self):
        self.fill(5, 3)
        self.comment(self.a, "segredo", True)
        before = self.api(self.b).get(self.url("reveal")).json()["scores"]
        r = self.api(self.a).patch(self.url("answers/T-1/sharing"), {"withdrawn": True}, format="json")
        self.assertEqual(r.status_code, 200)
        rb = self.api(self.b).get(self.url("reveal")).json()
        self.assertEqual(rb["scores"], before)
        item = rb["items"][0]
        self.assertIsNone(item["partner_answer"]); self.assertIsNone(item["partner_comment"])
        self.assertTrue(item["partner_guess_correct"])
        ra = self.api(self.a).get(self.url("reveal")).json()["items"][0]
        self.assertTrue(ra["my_withdrawn"]); self.assertEqual(ra["my_answer"], "A")
        self.assertEqual(Answer.objects.get(user=self.a, question_id="T-1").withdrawn_at is not None, True)
        for body in ({"withdrawn": False}, {"share_comment": True}):
            self.assertEqual(self.api(self.a).patch(self.url("answers/T-1/sharing"), body, format="json").status_code, 409)
        self.assertEqual(RoundResult.objects.get().score_j1, 5)

    def test_sharing_only_owner_and_valid_body(self):
        self.fill(1, 1)
        self.assertEqual(self.api(self.a).patch(self.url("answers/T-1/sharing"), {}, format="json").status_code, 422)
        self.assertEqual(self.api(self.a).patch(self.url("answers/ZZ/sharing"), {"withdrawn": True}, format="json").status_code, 404)

    def test_reflections_are_private(self):
        self.fill(1, 1)
        r = self.api(self.a).put(self.url("reflections/T-1"), {"mark": "SURPRISED"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.api(self.a).put(self.url("reflections/T-1"), {"mark": "KNEW_IT"}, format="json")
        self.assertEqual(Reflection.objects.count(), 1)
        self.assertEqual(self.api(self.a).get(self.url("reveal")).json()["items"][0]["my_reflection"], "KNEW_IT")
        self.assertIsNone(self.api(self.b).get(self.url("reveal")).json()["items"][0]["my_reflection"])
        self.assertEqual(self.api(self.a).put(self.url("reflections/T-1"), {"mark": "NOPE"}, format="json").status_code, 422)

    def test_isolation(self):
        self.fill(1, 1)
        self.assertEqual(self.api(self.c).get(self.url("reveal")).status_code, 404)
        admin = make_user("adm@x.com", "admin")
        self.assertIn(self.api(admin).get(self.url("reveal")).status_code, (403, 404))


class SeenAndRewardTests(RevealBase):
    def test_seen_both_moves_to_premiacao(self):
        self.fill(5, 3)
        self.assertEqual(self.api(self.a).post(self.url("reveal/seen")).json(), {"state": "REVELACAO"})
        self.assertEqual(self.api(self.a).post(self.url("reveal/seen")).json(), {"state": "REVELACAO"})
        self.assertEqual(self.api(self.b).post(self.url("reveal/seen")).json(), {"state": "PREMIACAO"})
        self.assertEqual(RevealSeen.objects.count(), 2)

    def test_winner_chooses_reward(self):
        self.fill(5, 3)
        self.round.state = "PREMIACAO"; self.round.save()
        body = {"reward_id": str(self.reward.id)}
        self.assertEqual(self.api(self.b).post(self.url("reward"), body, format="json").status_code, 403)
        self.assertEqual(self.api(self.a).post(self.url("reward"), {"reward_id": "bad"}, format="json").status_code, 422)
        self.assertEqual(self.api(self.a).post(self.url("reward"), body, format="json").json(), {"state": "CONCLUIDO"})
        self.round.refresh_from_db()
        self.assertEqual(self.round.state, "CONCLUIDO"); self.assertIsNotNone(self.round.closed_at)
        self.assertIsNotNone(RewardChoice.objects.get().chosen_at)
        self.assertEqual(self.api(self.a).post(self.url("reward"), body, format="json").status_code, 409)

    def test_reward_wrong_state(self):
        self.fill(5, 3)
        r = self.api(self.a).post(self.url("reward"), {"reward_id": str(self.reward.id)}, format="json")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "round_state_invalid"))

    def test_tie_propose_and_confirm(self):
        self.fill(4, 4)
        self.round.state = "PREMIACAO"; self.round.save()
        body = {"reward_id": str(self.reward.id)}
        self.assertEqual(self.api(self.b).post(self.url("reward/confirm")).status_code, 409)
        self.assertEqual(self.api(self.a).post(self.url("reward"), body, format="json").json(), {"state": "PREMIACAO"})
        choice = RewardChoice.objects.get()
        self.assertIsNone(choice.confirmed_by); self.assertIsNone(choice.chosen_at)
        self.assertEqual(self.api(self.a).post(self.url("reward/confirm")).status_code, 403)
        self.assertEqual(self.api(self.b).post(self.url("reward/confirm")).json(), {"state": "CONCLUIDO"})
        choice.refresh_from_db(); self.round.refresh_from_db()
        self.assertEqual(choice.confirmed_by, self.b); self.assertIsNotNone(choice.chosen_at)
        self.assertEqual(self.round.state, "CONCLUIDO")
