from .models import Level, Ping, RewardSuggestion, Track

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


def run_all() -> int:
    """Executa todos os seeds. Idempotente: pode rodar várias vezes."""
    return seed_pings() + seed_catalog_basics()
