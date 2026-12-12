"""Fluxo completo entre as fases: cadastro → vínculo → prêmio → trilha → rodada → revelação → prêmio → nível 2."""
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

REG = {"password": "safe-password-123", "birth_date": "1990-01-01", "accepts_terms": True}


def api(token=None):
    c = APIClient()
    if token:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


class FullFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        with override_settings(DEBUG=True):
            call_command("seed", verbosity=0)

    def register(self, email, name):
        r = api().post("/api/v1/auth/register", REG | {"email": email, "display_name": name}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["access_token"]

    def answer_all(self, c, rid, key, field):
        step = c.get(f"/api/v1/rounds/{rid}/step").json()
        self.assertEqual(len(step["questions"]), 7)
        for q in step["questions"]:
            body = {key: "A"} if key == "guessed_option" else {key: "B", "needs_context": False, "share_comment": False}
            r = c.put(f"/api/v1/rounds/{rid}/{field}/{q['question_id']}", body, format="json")
            self.assertEqual(r.status_code, 200, r.content)
        return c.post(f"/api/v1/rounds/{rid}/{field}/submit")

    def test_flow(self):
        ta, tb = self.register("a@example.com", "Ana"), self.register("b@example.com", "Beto")
        a, b = api(ta), api(tb)
        code = a.post("/api/v1/couples/invites").json()["code"]
        r = b.post("/api/v1/couples/invites/accept", {"code": code}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNotNone(a.get("/api/v1/me").json()["couple_id"])
        self.assertEqual(a.get("/api/v1/couples/me").json()["partner"]["display_name"], "Beto")

        tracks = a.get("/api/v1/tracks").json()
        self.assertTrue(all(t["playable"] for t in tracks))
        self.assertEqual(a.post("/api/v1/couples/me/enrollment", {"track_id": tracks[0]["id"]}, format="json").status_code, 201)
        self.assertEqual(b.post("/api/v1/couples/me/enrollment/accept").status_code, 200)
        levels = a.get("/api/v1/couples/me/levels").json()
        self.assertEqual(levels[0]["status"], "AVAILABLE")
        self.assertEqual(levels[1]["status"], "LOCKED")

        # a fase só começa quando os DOIS sugerem o prêmio dela
        self.assertEqual(a.post("/api/v1/levels/1/rounds").status_code, 409)
        rw = a.post("/api/v1/couples/me/rewards", {"title": "Noite de jogo", "level_number": 1}, format="json").json()
        self.assertEqual(a.post("/api/v1/levels/1/rounds").status_code, 409)  # falta o parceiro
        b.post("/api/v1/couples/me/rewards", {"title": "Cinema", "level_number": 1}, format="json")
        # a sugestão do parceiro fica oculta até a premiação
        listed = a.get("/api/v1/couples/me/rewards?level_number=1").json()
        self.assertEqual(sorted(x["title"] for x in listed), ["", "Noite de jogo"])

        rid = a.post("/api/v1/levels/1/rounds").json()["round"]["id"]
        self.assertEqual(self.answer_all(a, rid, "selected_option", "my-answers").status_code, 200)
        self.assertEqual(b.get(f"/api/v1/rounds/{rid}/step").json()["action"], "GUESS")
        self.assertEqual(a.get(f"/api/v1/rounds/{rid}/step").json()["action"], "WAIT")
        self.assertEqual(self.answer_all(b, rid, "guessed_option", "my-guesses").status_code, 200)
        self.assertEqual(self.answer_all(b, rid, "selected_option", "my-answers").status_code, 200)
        r = self.answer_all(a, rid, "guessed_option", "my-guesses")
        self.assertEqual(r.json()["state"], "REVELACAO", r.content)

        rev = a.get(f"/api/v1/rounds/{rid}/reveal").json()
        self.assertEqual(len(rev["items"]), 7)
        self.assertIn("my_withdrawn", rev["items"][0])
        a.post(f"/api/v1/rounds/{rid}/reveal/seen")
        self.assertEqual(b.post(f"/api/v1/rounds/{rid}/reveal/seen").json()["state"], "PREMIACAO")

        winner = {"ME": a, "PARTNER": b}.get(rev["scores"]["winner"])
        if winner is None:  # empate: um propõe, o outro confirma
            self.assertEqual(a.post(f"/api/v1/rounds/{rid}/reward", {"reward_id": rw["id"]}, format="json").status_code, 200)
            self.assertEqual(b.post(f"/api/v1/rounds/{rid}/reward/confirm").json()["state"], "CONCLUIDO")
        else:
            r = winner.post(f"/api/v1/rounds/{rid}/reward", {"reward_id": rw["id"]}, format="json")
            self.assertEqual(r.json()["state"], "CONCLUIDO", r.content)
        self.assertEqual(a.get(f"/api/v1/rounds/{rid}/step").json()["action"], "DONE")

        levels = a.get("/api/v1/couples/me/levels").json()
        self.assertEqual(levels[0]["status"], "DONE")
        self.assertEqual(levels[1]["status"], "AVAILABLE")
        hist = a.get("/api/v1/couples/me/history").json()
        self.assertEqual(len(hist["items"]), 1)
