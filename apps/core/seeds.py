import os
import secrets
from datetime import date

from django.utils import timezone

from .models import Level, Ping, Question, RewardSuggestion, Track, User
from .security import hash_password

PINGS = ["pong", "hello from seed"]
TRACKS = [
    (1, "Descoberta", "Conversa leve para conhecer preferências."),
    (2, "Conexão", "Conversas sobre rotinas e afinidades."),
    (3, "Profundidade", "Conversas cuidadosas sobre expectativas."),
]
REWARDS = ["Escolher um filme juntos", "Preparar uma bebida favorita", "Passeio em um lugar agradável", "Noite de jogo", "Cozinhar uma receita nova", "Tempo sem telas"]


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
    for title in REWARDS:
        _, was_created = RewardSuggestion.objects.get_or_create(title=title)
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
                if Question.objects.filter(model_id=track_id, level_number=number, position=position, active=True).exclude(question_id__startswith="M").exists():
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
    return seed_pings() + seed_catalog_basics()
