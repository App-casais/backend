from .models import Ping

PINGS = ["pong", "hello from seed"]


def seed_pings() -> int:
    return sum(Ping.objects.get_or_create(message=m)[1] for m in PINGS)


def run_all() -> int:
    """Executa todos os seeds. Idempotente: pode rodar várias vezes."""
    return seed_pings()
