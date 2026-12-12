from rest_framework.test import APIClient

from apps.core.models import CoupleReward, RewardChoice, RoundResult
from apps.core.tests.test_rounds import RoundBase

API = "/api/v1"


class RewardsPerLevelTests(RoundBase):
    def setUp(self):
        super().setUp()
        CoupleReward.objects.all().delete()

    def reward(self, level, status="ACCEPTED", by=None):
        return CoupleReward.objects.create(couple=self.couple, title=f"R{level}", proposed_by=by or self.a, status=status, level_number=level, track_id=90)

    def test_level_number_required_and_valid(self):
        for body in ({"title": "x"}, {"title": "x", "level_number": 0}, {"title": "x", "level_number": 11},
                     {"title": "x", "level_number": "1"}, {"title": "x", "level_number": True}):
            r = self.ca.post(f"{API}/couples/me/rewards", body, format="json")
            self.assertEqual((r.status_code, r.json()["error"]["code"]), (400, "validation_error"), body)
        r = self.ca.post(f"{API}/couples/me/rewards", {"title": "x", "level_number": 2}, format="json")
        self.assertEqual((r.status_code, r.json()["level_number"]), (201, 2))

    def test_list_filter_and_flags(self):
        r1, r2 = self.reward(1), self.reward(2)
        self.assertEqual(len(self.ca.get(f"{API}/couples/me/rewards").json()), 2)
        items = self.ca.get(f"{API}/couples/me/rewards?level_number=2").json()
        self.assertEqual([i["id"] for i in items], [str(r2.id)])
        self.assertEqual((items[0]["chosen"], items[0]["winner"], items[0]["won_round_id"]), (False, None, None))
        self.assertEqual(self.ca.get(f"{API}/couples/me/rewards?level_number=x").status_code, 400)

    def test_chosen_winner_perspective(self):
        rw = self.reward(1)
        self.reward(1, by=self.b)
        rid = self.ca.post(f"{API}/levels/1/rounds").json()["round"]["id"]
        from django.utils import timezone
        RoundResult.objects.create(round_id=rid, score_j1=3, score_j2=1, winner="J1")
        RewardChoice.objects.create(round_id=rid, couple_reward=rw, proposed_by=self.a, chosen_at=timezone.now())
        me = next(i for i in self.ca.get(f"{API}/couples/me/rewards").json() if i["chosen"])
        partner = next(i for i in self.cb.get(f"{API}/couples/me/rewards").json() if i["chosen"])
        self.assertEqual((me["chosen"], me["winner"], me["won_round_id"]), (True, "ME", rid))
        self.assertEqual(partner["winner"], "PARTNER")

    def test_round_requires_both_suggestions_for_its_level(self):
        self.reward(2)
        r = self.ca.post(f"{API}/levels/1/rounds")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "rewards_required"))
        self.reward(1)  # só a Ana sugeriu a fase 1
        self.assertEqual(self.ca.post(f"{API}/levels/1/rounds").status_code, 409)
        self.reward(1, by=self.b)  # agora os dois
        self.assertEqual(self.ca.post(f"{API}/levels/1/rounds").status_code, 201)

    def test_one_suggestion_per_person_per_level_is_replaced(self):
        r1 = self.ca.post(f"{API}/couples/me/rewards", {"title": "A", "level_number": 1}, format="json")
        r2 = self.ca.post(f"{API}/couples/me/rewards", {"title": "B", "level_number": 1}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (201, 200))
        self.assertEqual(CoupleReward.objects.filter(proposed_by=self.a, level_number=1).count(), 1)
        self.assertEqual(CoupleReward.objects.get(proposed_by=self.a).title, "B")

    def test_partner_suggestion_hidden_until_reward_stage(self):
        self.reward(1)
        self.reward(1, by=self.b)
        rid = self.ca.post(f"{API}/levels/1/rounds").json()["round"]["id"]
        theirs = [i for i in self.ca.get(f"{API}/couples/me/rewards").json() if i.get("hidden")]
        self.assertEqual(len(theirs), 1)
        from apps.core.models import Round
        Round.objects.filter(id=rid).update(state="PREMIACAO")
        self.assertFalse(any(i.get("hidden") for i in self.ca.get(f"{API}/couples/me/rewards").json()))

    def test_reward_is_exclusive_to_its_track_level(self):
        """Fase 1 do nível 90 ≠ fase 1 de outro nível: sugestões de outro nível não liberam esta fase."""
        from apps.core.models import Track
        Track.objects.create(id=91, name="Outro", profile="p")
        for who in (self.a, self.b):
            CoupleReward.objects.create(couple=self.couple, title="outro nível", proposed_by=who, status="PROPOSED", level_number=1, track_id=91)
        r = self.ca.post(f"{API}/levels/1/rounds")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "rewards_required"))
        # e a lista da fase só traz as do nível ativo
        self.assertEqual(self.ca.get(f"{API}/couples/me/rewards?level_number=1").json(), [])
        self.assertEqual(len(self.ca.get(f"{API}/couples/me/rewards").json()), 2)  # troféus: todas, com track_id
        self.reward(1)
        self.reward(1, by=self.b)
        self.assertEqual(self.ca.post(f"{API}/levels/1/rounds").status_code, 201)

    def test_resubmitting_suggestion_is_idempotent(self):
        for _ in range(3):
            self.ca.post(f"{API}/couples/me/rewards", {"title": "Mesma", "level_number": 1}, format="json")
        self.assertEqual(CoupleReward.objects.filter(proposed_by=self.a, level_number=1, track_id=90).count(), 1)
