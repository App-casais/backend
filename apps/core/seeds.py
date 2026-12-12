import json
import os
import secrets
from datetime import date
from pathlib import Path

from django.utils import timezone

from .models import Level, Ping, Question, QuestionVersion, RewardSuggestion, Track, User
from .security import hash_password

QUESTION_BANK = Path(__file__).parent / "seed_data" / "banco_perguntas.json"
REWARD_CATALOG = Path(__file__).parent / "seed_data" / "catalogo_premiacoes.json"
PINGS = ["pong", "hello from seed"]
TRACKS = [
    (1, "Descoberta", "Conversa leve para conhecer preferências."),
    (2, "Conexão", "Conversas sobre rotinas e afinidades."),
    (3, "Profundidade", "Conversas cuidadosas sobre expectativas."),
]


def seed_pings() -> int:
    return sum(Ping.objects.get_or_create(message=m)[1] for m in PINGS)


def seed_catalog_basics() -> int:
    created = 0
    for track_id, name, profile in TRACKS:
        _, was_created = Track.objects.get_or_create(id=track_id, defaults={"name": name, "profile": profile})
        created += was_created
        for number in range(1, 11):
            _, was_created = Level.objects.get_or_create(track_id=track_id, number=number, defaults={"theme": f"Nível {number}"})
            created += was_created
    return created + seed_reward_catalog()


def seed_reward_catalog(path=REWARD_CATALOG) -> int:
    """Catálogo de prêmios: 3 níveis x 10 fases x 4 sugestões (JSON em seed_data/). Idempotente;
    remove sugestões que saíram do catálogo (o prêmio do casal guarda só o título, nada aponta para elas)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    created, codes = 0, []
    for nivel in data["niveis"]:
        for fase in nivel["fases"]:
            for position, s in enumerate(fase["grupo_premiacao"]["sugestoes"], start=1):
                codes.append(s["id"])
                _, was_created = RewardSuggestion.objects.update_or_create(code=s["id"], defaults={
                    "track_id": nivel["nivel"], "level_number": fase["fase"], "position": position,
                    "title": s["titulo"], "description": s["descricao"]})
                created += was_created
    RewardSuggestion.objects.exclude(code__in=codes).delete()
    return created


def seed_question_bank(path=QUESTION_BANK) -> int:
    """Catálogo padrão: 3 trilhas x 10 níveis x 2 rodadas x 7 perguntas (JSON em seed_data/). Idempotente."""
    seed_catalog_basics()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for m in data["modelos"]:
        Track.objects.filter(id=m["id"]).update(name=m["nome"])
    created = 0
    for q in data["perguntas"]:
        Level.objects.filter(track_id=q["modelo"], number=q["nivel"]).update(theme=q["nivel_titulo"])
        alt = q["alternativas"]
        current = Question.objects.filter(question_id=q["id"]).first()
        if current and (current.prompt, current.option_a, current.option_b, current.option_c, current.option_d) != (
                q["pergunta"], alt["A"], alt["B"], alt["C"], alt["D"]):
            QuestionVersion.objects.get_or_create(question=current, content_version=current.content_version, defaults={"snapshot": {
                "prompt": current.prompt, "options": current.options}})
            current.content_version += 1
            current.save(update_fields=["content_version"])
        _, was_created = Question.objects.update_or_create(question_id=q["id"], defaults={
            "model_id": q["modelo"], "level_number": q["nivel"], "round_number": q["rodada"], "position": q["ordem"],
            "prompt": q["pergunta"], "option_a": alt["A"], "option_b": alt["B"], "option_c": alt["C"], "option_d": alt["D"],
            "theme": q["nivel_titulo"], "intimacy_level": q.get("intimacy_level", (q["nivel"] - 1) // 2 + 1), "active": True})
        created += was_created
    return created


def seed_demo_catalog() -> int:
    """Catálogo DEMO neutro: 3 trilhas x 10 níveis x 7 perguntas placeholder (só para dev)."""
    seed_catalog_basics()
    created = 0
    for track_id, _, _ in TRACKS:
        for level in Level.objects.filter(track_id=track_id):
            for position in range(1, 8):
                number = level.number
                if Question.objects.filter(model_id=track_id, level_number=number, round_number=1, position=position, active=True).exists():
                    continue
                _, was_created = Question.objects.get_or_create(
                    question_id=f"M{track_id}-{(number - 1) * 7 + position:03d}",
                    defaults={"model_id": track_id, "level_number": number, "position": position, "theme": level.theme,
                              "prompt": f"Pergunta de exemplo {position} do nível {number} (trilha {track_id})?",
                              "option_a": "Opção A", "option_b": "Opção B", "option_c": "Opção C", "option_d": "Opção D",
                              "intimacy_level": (number - 1) // 2 + 1})
                created += was_created
    return created


def seed_demo_users() -> tuple:
    """Contas DEMO (sem vínculo). Senha de DEMO_PASSWORD ou gerada; retorna (criadas, senha gerada)."""
    password = os.environ.get("DEMO_PASSWORD")
    generated = None
    if not password:
        password = generated = secrets.token_urlsafe(12)
    created = 0
    for email, name in (("ana@example.com", "Ana"), ("leo@example.com", "Leo")):
        _, was_created = User.objects.get_or_create(email=email, defaults={
            "password_hash": hash_password(password), "display_name": name, "birth_date": date(1990, 1, 1), "terms_accepted_at": timezone.now()})
        created += was_created
    return created, generated if created else None


def run_all() -> int:
    """Executa todos os seeds. Idempotente: pode rodar várias vezes."""
    return seed_pings() + seed_catalog_basics() + seed_question_bank()
