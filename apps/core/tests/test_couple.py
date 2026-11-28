from datetime import timedelta
from threading import Thread

from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import security
from apps.core.models import Couple, CoupleInvite, CoupleMember, Track, TrackEnrollment, User


def make_user(name, role=User.Role.USER):
    return User.objects.create(email=f"{name}@example.com", password_hash="x", display_name=name, birth_date="1990-01-01",
                               role=role, terms_accepted_at=timezone.now())


def client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")
    return c


def link(a, b):
    couple = Couple.objects.create()
    CoupleMember.objects.create(couple=couple, user=a)
    CoupleMember.objects.create(couple=couple, user=b)
    return couple


class CoupleTests(TestCase):
    def setUp(self):
        self.a, self.b, self.c = make_user("ana"), make_user("bia"), make_user("cris")
        self.ca, self.cb, self.cc = client_for(self.a), client_for(self.b), client_for(self.c)

    def invite(self):
        r = self.ca.post("/api/v1/couples/invites")
        self.assertEqual(r.status_code, 201)
        return r.json()["code"]

    def test_happy_path(self):
        code = self.invite()
        self.assertEqual(len(code), 10)
        self.assertEqual(code, code.upper())
        invite = CoupleInvite.objects.get()
        self.assertEqual(invite.code_hash, security.hash_token(code))
        self.assertNotIn(code, invite.code_hash)
        r = self.cb.post("/api/v1/couples/invites/accept", {"code": code.lower()}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["couple"]["partner"], {"display_name": "ana"})
        for client, name in ((self.ca, "bia"), (self.cb, "ana")):
            me = client.get("/api/v1/couples/me").json()
            self.assertEqual(me["partner"], {"display_name": name})
            self.assertEqual(set(me), {"id", "partner", "linked_at"})
        self.assertEqual(self.cc.get("/api/v1/couples/me").status_code, 404)

    def test_invalid_used_expired_own_are_identical_404(self):
        code = self.invite()
        responses = [self.cb.post("/api/v1/couples/invites/accept", {"code": "ZZZZZZZZZZ"}, format="json"),
                     self.ca.post("/api/v1/couples/invites/accept", {"code": code}, format="json"),
                     self.cb.post("/api/v1/couples/invites/accept", {}, format="json")]
        CoupleInvite.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        responses.append(self.cb.post("/api/v1/couples/invites/accept", {"code": code}, format="json"))
        for r in responses:
            self.assertEqual(r.status_code, 404)
            self.assertEqual(r.json(), responses[0].json())
        CoupleInvite.objects.update(expires_at=timezone.now() + timedelta(hours=1))
        self.assertEqual(self.cb.post("/api/v1/couples/invites/accept", {"code": code}, format="json").status_code, 201)
        self.assertEqual(self.cc.post("/api/v1/couples/invites/accept", {"code": code}, format="json").status_code, 404)

    def test_new_invite_cancels_previous(self):
        first = self.invite()
        second = self.invite()
        self.assertEqual(CoupleInvite.objects.filter(cancelled_at__isnull=True).count(), 1)
        self.assertEqual(self.cb.post("/api/v1/couples/invites/accept", {"code": first}, format="json").status_code, 404)
        self.assertEqual(self.cb.post("/api/v1/couples/invites/accept", {"code": second}, format="json").status_code, 201)

    def test_already_linked_cannot_invite_or_accept(self):
        link(self.a, self.b)
        self.assertEqual(self.ca.post("/api/v1/couples/invites").status_code, 409)
        code = client_for(self.c).post("/api/v1/couples/invites").json()["code"]
        self.assertEqual(self.cb.post("/api/v1/couples/invites/accept", {"code": code}, format="json").status_code, 404)

    def test_admin_forbidden(self):
        admin = make_user("root", User.Role.ADMIN)
        client = client_for(admin)
        self.assertEqual(client.post("/api/v1/couples/invites").status_code, 403)
        self.assertEqual(client.post("/api/v1/couples/invites/accept", {"code": "X"}, format="json").status_code, 403)
        self.assertEqual(client.get("/api/v1/couples/me").status_code, 403)
        self.assertEqual(APIClient().post("/api/v1/couples/invites").status_code, 401)

    def test_accept_rate_limit(self):
        for _ in range(10):
            self.assertEqual(self.cb.post("/api/v1/couples/invites/accept", {"code": "NOPE"}, format="json").status_code, 404)
        r = self.cb.post("/api/v1/couples/invites/accept", {"code": "NOPE"}, format="json")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (429, "rate_limited"))

    def test_unlink(self):
        couple = link(self.a, self.b)
        enrollment = TrackEnrollment.objects.create(couple=couple, track=Track.objects.create(id=1, name="t", profile="p"),
                                                    status="ACTIVE", proposed_by=self.a)
        self.assertEqual(self.ca.delete("/api/v1/couples/me").status_code, 204)
        couple.refresh_from_db()
        self.assertIsNotNone(couple.unlinked_at)
        self.assertIsNotNone(couple.purge_after)
        self.assertFalse(CoupleMember.objects.filter(left_at__isnull=True).exists())
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, "ARCHIVED")
        self.assertEqual(self.ca.get("/api/v1/couples/me").status_code, 404)
        self.assertEqual(self.cb.get("/api/v1/couples/me").status_code, 404)
        self.assertEqual(self.cb.delete("/api/v1/couples/me").status_code, 404)
        # após desvincular, ambos podem se vincular de novo
        self.assertEqual(self.ca.post("/api/v1/couples/invites").status_code, 201)

    def test_isolation_between_couples(self):
        d = make_user("dani")
        link(self.a, self.b)
        link(self.c, d)
        self.assertEqual(self.ca.get("/api/v1/couples/me").json()["partner"]["display_name"], "bia")
        self.assertEqual(client_for(d).get("/api/v1/couples/me").json()["partner"]["display_name"], "cris")
        self.ca.delete("/api/v1/couples/me")
        self.assertEqual(self.cc.get("/api/v1/couples/me").status_code, 200)


class ConcurrentAcceptTests(TransactionTestCase):
    def test_only_one_accept_succeeds(self):
        a, b, c = make_user("ana"), make_user("bia"), make_user("cris")
        code = client_for(a).post("/api/v1/couples/invites").json()["code"]
        results = []

        def accept(user):
            try:
                results.append(client_for(user).post("/api/v1/couples/invites/accept", {"code": code}, format="json").status_code)
            finally:
                connection.close()

        threads = [Thread(target=accept, args=(u,)) for u in (b, c)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(results), [201, 404])
        self.assertEqual(Couple.objects.count(), 1)
