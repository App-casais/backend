from django.core.management.base import BaseCommand

from apps.core.seeds import run_all


class Command(BaseCommand):
    help = "Popula o banco com dados iniciais (idempotente)."

    def handle(self, *args, **options):
        created = run_all()
        self.stdout.write(self.style.SUCCESS(f"Seed concluído: {created} registro(s) criado(s)."))
