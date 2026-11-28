from django.core.management.base import BaseCommand

from django.conf import settings

from apps.core.seeds import run_all, seed_demo_catalog, seed_demo_users


class Command(BaseCommand):
    help = "Popula o banco com dados iniciais (idempotente)."

    def add_arguments(self, parser):
        parser.add_argument("--no-demo-catalog", action="store_true", help="Não gera o catálogo DEMO (gerado por padrão só com DEBUG).")
        parser.add_argument("--demo-users", action="store_true", help="Cria ana@example.com e leo@example.com (senha em DEMO_PASSWORD ou gerada).")

    def handle(self, *args, **options):
        created = run_all()
        if settings.DEBUG and not options["no_demo_catalog"]:
            created += seed_demo_catalog()
        if options["demo_users"]:
            users, generated = seed_demo_users()
            created += users
            if generated:
                self.stdout.write(f"Senha das contas DEMO: {generated}")
        self.stdout.write(self.style.SUCCESS(f"Seed concluído: {created} registro(s) criado(s)."))
