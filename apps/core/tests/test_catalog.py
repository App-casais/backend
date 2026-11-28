from datetime import date

from django.test import TestCase
from rest_framework.test import APIClient

from apps.core import security
from apps.core.catalog import validate_catalog
from apps.core.models import AuditLog, CatalogImport, Question, QuestionVersion, User

URL = "/api/v1/admin/catalog/"


def make_user(email, role="user"):
    return User.objects.create(email=email, password_hash=security.hash_password("safe-password-123"), display_name="X",
                               birth_date=date(1990, 1, 1), terms_accepted_at="2024-01-01T00:00:00Z", role=role)


def client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {security.issue_access_token(user)}")
    return c


def item(position=1, model_id=1, level=1, **extra):
    base = {"question_id": f"M{model_id}-{level * 10 + position:03d}", "model_id": model_id, "level_number": level, "position": position,
            "prompt": f"Pergunta neutra {position}?", "options": {"A": "a1", "B": "b1", "C": "c1", "D": "d1"},
            "theme": "tema", "intimacy_level": 1}
    return base | extra


def catalog(n=7, **kw):
    return {"schema_version": 1, "questions": [item(p, **kw) for p in range(1, n + 1)]}


class ValidatorTests(TestCase):
    def issues(self, payload):
        return {(e["index"], e["field"]) for e in validate_catalog(payload)}

    def test_valid(self):
        self.assertEqual(validate_catalog(catalog()), [])

    def test_schema_version_and_empty(self):
        self.assertIn((None, "schema_version"), self.issues({"schema_version": 2, "questions": [item()]}))
        self.assertIn((None, "questions"), self.issues({"schema_version": 1, "questions": []}))

    def test_item_rules(self):
        cases = {
            "options": item(options={"A": "a", "B": "b", "C": "c"}),
            "prompt": item(prompt="x" * 401),
            "options.A": item(options={"A": "<b>", "B": "b", "C": "c", "D": "d"}),
            "position": item(position=8),
            "model_id": item(model_id=4),
            "intimacy_level": item(intimacy_level=0),
            "question_id": item(question_id="X-1"),
            "extra": item(extra=1),
        }
        for field, bad in cases.items():
            self.assertTrue(validate_catalog({"schema_version": 1, "questions": [bad]}), field)
        errs = validate_catalog({"schema_version": 1, "questions": [item(options={"A": "a", "B": "a", "C": "c", "D": "d"})]})
        self.assertEqual(errs[0]["field"], "options")
        errs = validate_catalog({"schema_version": 1, "questions": [item(question_id="M2-001")]})
        self.assertEqual((errs[0]["index"], errs[0]["field"]), (0, "question_id"))

    def test_duplicates(self):
        self.assertIn((1, "question_id"), self.issues({"schema_version": 1, "questions": [item(1), item(1)]}))
        other = item(1, question_id="M1-999")
        self.assertIn((1, "position"), self.issues({"schema_version": 1, "questions": [item(1), other]}))
        self.assertEqual(self.issues({"schema_version": 1, "questions": [item(1), other | {"active": False}]}), set())

    def test_too_many(self):
        self.assertTrue(validate_catalog({"schema_version": 1, "questions": [item()] * 301}))


class CatalogApiTests(TestCase):
    def setUp(self):
        self.admin = client_for(make_user("admin@example.com", "admin"))
        self.user = client_for(make_user("u@example.com"))

    def url(self, path):
        return "/api/v1/admin/audit-log" if path == "AUDIT" else URL + path

    def post(self, payload, dry="false", client=None):
        return (client or self.admin).post(f"{URL}import?dry_run={dry}", payload, format="json")

    def test_permissions(self):
        for method, path in (("get", "imports"), ("get", "questions"), ("get", "AUDIT"), ("post", "import")):
            self.assertEqual(getattr(self.user, method)(self.url(path)).status_code, 403, path)
            self.assertEqual(getattr(APIClient(), method)(self.url(path)).status_code, 401, path)

    def test_import_creates_and_is_idempotent(self):
        r = self.post(catalog())
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json()["status"], r.json()["created"], r.json()["errors"]), ("APPLIED", 7, []))
        rec = CatalogImport.objects.get(id=r.json()["import_id"])
        self.assertEqual(rec.payload["schema_version"], 1)
        self.assertTrue(CatalogImport.objects.filter(payload__schema_version=1).exists())
        r = self.post(catalog())
        self.assertEqual((r.json()["unchanged"], r.json()["created"]), (7, 0))

    def test_invalid_rejects_all(self):
        payload = catalog()
        payload["questions"][3]["options"].pop("D")
        r = self.post(payload)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "REJECTED")
        self.assertEqual(r.json()["errors"][0]["index"], 3)
        self.assertEqual(Question.objects.count(), 0)

    def test_dry_run(self):
        r = self.post(catalog(), dry="true")
        self.assertEqual((r.json()["status"], r.json()["created"]), ("DRY_RUN", 7))
        self.assertEqual(Question.objects.count(), 0)
        self.assertEqual(CatalogImport.objects.filter(status="DRY_RUN").count(), 1)

    def test_update_versions(self):
        self.post(catalog())
        payload = catalog()
        payload["questions"][0]["prompt"] = "Texto novo?"
        r = self.post(payload)
        self.assertEqual((r.json()["updated"], r.json()["unchanged"]), (1, 6))
        q = Question.objects.get(question_id="M1-011")
        self.assertEqual(q.content_version, 2)
        v = QuestionVersion.objects.get(question=q)
        self.assertEqual((v.content_version, v.snapshot["prompt"]), (1, "Pergunta neutra 1?"))

    def test_position_taken(self):
        self.post(catalog())
        r = self.post({"schema_version": 1, "questions": [item(1, question_id="M1-900")]})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["error"]["code"], "position_taken")
        self.assertFalse(Question.objects.filter(question_id="M1-900").exists())
        # trocar: desativar a antiga no mesmo arquivo libera a posição
        r = self.post({"schema_version": 1, "questions": [item(1, question_id="M1-900"), item(1, active=False)]})
        self.assertEqual(r.json()["status"], "APPLIED")

    def test_patch_question_and_conflict(self):
        self.post(catalog())
        self.assertFalse(self.admin.patch(f"{URL}questions/M1-011", {"active": False}, format="json").json()["active"])
        Question.objects.create(question_id="M1-900", model_id=1, level_number=1, position=1, prompt="p", option_a="a", option_b="b",
                                option_c="c", option_d="d", theme="t", intimacy_level=1)
        r = self.admin.patch(f"{URL}questions/M1-011", {"active": True}, format="json")
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "position_taken"))
        self.assertEqual(self.user.patch(f"{URL}questions/M1-011", {"active": True}, format="json").status_code, 403)

    def test_lists_and_audit_without_content(self):
        self.post(catalog())
        r = self.admin.get(f"{URL}questions?model_id=1&level_number=1&active=true&limit=3")
        self.assertEqual((len(r.json()["items"]), r.json()["next_cursor"]), (3, "3"))
        self.assertNotIn("prompt", r.json()["items"][0])
        r = self.admin.get(f"{URL}questions?limit=3&cursor=6")
        self.assertEqual((len(r.json()["items"]), r.json()["next_cursor"]), (1, None))
        imports = self.admin.get(f"{URL}imports").json()["items"]
        detail = self.admin.get(f"{URL}imports/{imports[0]['id']}").json()
        self.assertEqual(len(detail["payload"]["questions"]), 7)
        log = self.admin.get("/api/v1/admin/audit-log").json()["items"]
        self.assertEqual(log[0]["action"], "catalog.import")
        self.assertNotIn("Pergunta neutra", str(AuditLog.objects.values_list("meta", flat=True).all()))
