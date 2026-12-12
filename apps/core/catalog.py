"""Validador (puro) e importador transacional do catálogo de perguntas."""
import hashlib
import json
import re

from django.db import transaction

from .models import CatalogImport, Question, QuestionVersion

SCHEMA_VERSION = 1
MAX_BODY_BYTES = 1024 * 1024
MAX_QUESTIONS = 300
MAX_PROMPT = 400
MAX_OPTION = 200
MAX_THEME = 120
INTIMACY_RANGE = (1, 5)
ID_RE = re.compile(r"^M(\d+)-(?:\d+|N\d{2}-R\d-Q\d{2})$")
FIELDS = {"question_id", "model_id", "level_number", "round_number", "position", "prompt", "options", "theme", "intimacy_level", "active"}
REQUIRED = FIELDS - {"active", "round_number"}


def _int(value, low, high):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _text(value, limit):
    """Retorna None se válido, senão o motivo."""
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty string"
    if len(value) > limit:
        return f"must have at most {limit} characters"
    if "<" in value or ">" in value:
        return "must not contain HTML"
    return None


def validate_question(item):
    """Lista de (field, issue) de um item."""
    if not isinstance(item, dict):
        return [("", "must be an object")]
    errors = [(name, "unknown field") for name in item if name not in FIELDS]
    errors += [(name, "required") for name in REQUIRED if name not in item]
    for name, low, high in (("model_id", 1, 3), ("level_number", 1, 10), ("round_number", 1, 2), ("position", 1, 7), ("intimacy_level", *INTIMACY_RANGE)):
        if name in item and not _int(item[name], low, high):
            errors.append((name, f"must be an integer between {low} and {high}"))
    for name, limit in (("prompt", MAX_PROMPT), ("theme", MAX_THEME)):
        if name in item and (issue := _text(item[name], limit)):
            errors.append((name, issue))
    if "question_id" in item:
        match = ID_RE.match(item["question_id"]) if isinstance(item["question_id"], str) else None
        if not match or len(item["question_id"]) > 32:
            errors.append(("question_id", "must look like M<model_id>-<number>"))
        elif _int(item.get("model_id"), 1, 3) and int(match.group(1)) != item["model_id"]:
            errors.append(("question_id", "prefix must match model_id"))
    if "active" in item and not isinstance(item["active"], bool):
        errors.append(("active", "must be a boolean"))
    if "options" in item:
        options = item["options"]
        if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
            errors.append(("options", "must have exactly keys A, B, C, D"))
        else:
            for key, value in options.items():
                if issue := _text(value, MAX_OPTION):
                    errors.append((f"options.{key}", issue))
            if all(isinstance(v, str) for v in options.values()) and len({v.strip() for v in options.values()}) < 4:
                errors.append(("options", "options must be distinct"))
    return errors


def validate_catalog(payload):
    """Valida o JSON já lido; devolve [{index, field, issue}] (index None = arquivo)."""
    def err(index, field, issue):
        return {"index": index, "field": field, "issue": issue}

    if not isinstance(payload, dict):
        return [err(None, "", "must be an object")]
    errors = [err(None, name, "unknown field") for name in payload if name not in ("schema_version", "questions")]
    if payload.get("schema_version") != SCHEMA_VERSION or isinstance(payload.get("schema_version"), bool):
        errors.append(err(None, "schema_version", f"must be {SCHEMA_VERSION}"))
    questions = payload.get("questions")
    if not isinstance(questions, list) or not questions:
        return errors + [err(None, "questions", "must be a non-empty list")]
    if len(questions) > MAX_QUESTIONS:
        return errors + [err(None, "questions", f"at most {MAX_QUESTIONS} questions per import")]
    ids, positions = {}, {}
    for index, item in enumerate(questions):
        errors += [err(index, field, issue) for field, issue in validate_question(item)]
        if not isinstance(item, dict):
            continue
        qid = item.get("question_id")
        if isinstance(qid, str):
            if qid in ids:
                errors.append(err(index, "question_id", "duplicated in file"))
            ids[qid] = index
        slot = (item.get("model_id"), item.get("level_number"), item.get("round_number", 1), item.get("position"))
        if item.get("active", True) is True and all(_int(v, 1, 10) for v in slot):
            if slot in positions:
                errors.append(err(index, "position", "position already used by another active question in file"))
            positions[slot] = index
    return errors


def _content(item):
    return {"prompt": item["prompt"], "option_a": item["options"]["A"], "option_b": item["options"]["B"],
            "option_c": item["options"]["C"], "option_d": item["options"]["D"]}


def _meta(item):
    return {"model_id": item["model_id"], "level_number": item["level_number"], "round_number": item.get("round_number", 1), "position": item["position"],
            "theme": item["theme"], "intimacy_level": item["intimacy_level"], "active": item.get("active", True)}


def snapshot(question):
    return {"model_id": question.model_id, "level_number": question.level_number, "round_number": question.round_number, "position": question.position,
            "prompt": question.prompt, "options": question.options, "theme": question.theme,
            "intimacy_level": question.intimacy_level, "active": question.active}


def position_taken(model_id, level_number, round_number, position, exclude_id):
    return Question.objects.filter(model_id=model_id, level_number=level_number, round_number=round_number, position=position, active=True).exclude(pk=exclude_id).exists()


class _Rollback(Exception):
    pass


def _apply(questions):
    """Aplica os itens (dentro de transação). Devolve (counts, errors)."""
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    errors = []
    # desativações primeiro: liberam posições para ativações do mesmo arquivo
    order = sorted(enumerate(questions), key=lambda pair: pair[1].get("active", True))
    for index, item in order:
        meta, content = _meta(item), _content(item)
        question = Question.objects.select_for_update().filter(pk=item["question_id"]).first()
        if meta["active"] and position_taken(meta["model_id"], meta["level_number"], meta["round_number"], meta["position"], item["question_id"]):
            errors.append({"index": index, "field": "position", "issue": "position_taken"})
            continue
        if question is None:
            Question.objects.create(question_id=item["question_id"], **meta, **content)
            counts["created"] += 1
            continue
        text_changed = any(getattr(question, k) != v for k, v in content.items())
        meta_changed = any(getattr(question, k) != v for k, v in meta.items())
        if not text_changed and not meta_changed:
            counts["unchanged"] += 1
            continue
        if text_changed:
            QuestionVersion.objects.create(question=question, content_version=question.content_version, snapshot=snapshot(question))
            question.content_version += 1
        for key, value in {**meta, **content}.items():
            setattr(question, key, value)
        question.save()
        counts["updated"] += 1
    return counts, errors


def import_catalog(payload, admin, dry_run):
    """Valida e importa. Devolve (CatalogImport, taken) onde taken indica conflito de posição."""
    file_hash = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    errors = validate_catalog(payload)
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    if not errors:
        try:
            with transaction.atomic():
                counts, errors = _apply(payload["questions"])
                if errors or dry_run:
                    raise _Rollback
        except _Rollback:
            pass
    if errors:
        counts, status = {"created": 0, "updated": 0, "unchanged": 0}, CatalogImport.Status.REJECTED
    else:
        status = CatalogImport.Status.DRY_RUN if dry_run else CatalogImport.Status.APPLIED
    record = CatalogImport.objects.create(
        admin=admin, file_hash=file_hash, payload=payload, status=status, errors=errors,
        created_count=counts["created"], updated_count=counts["updated"], unchanged_count=counts["unchanged"])
    return record, any(e["issue"] == "position_taken" for e in errors)
