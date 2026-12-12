from django.core.management.base import BaseCommand

from django.conf import settings

from apps.core.seeds import run_all, seed_demo_catalog, seed_demo_users


class Command(BaseCommand):
    help = "Popula o banco com dados iniciais (idempotente)."

    def add_arguments(self, parser):
        parser.add_argument("--no-demo-catalog", action="store_true", help="(obsoleto) O catálogo DEMO só é gerado com --demo-catalog.")
        parser.add_argument("--demo-catalog", action="store_true", help="Gera catálogo placeholder (só se faltar pergunta).")
        parser.add_argument("--demo-users", action="store_true", help="Cria ana@example.com e leo@example.com (senha em DEMO_PASSWORD ou gerada).")

    def handle(self, *args, **options):
        created = run_all()
        if options["demo_catalog"]:
            created += seed_demo_catalog()
        if options["demo_users"]:
            users, generated = seed_demo_users()
            created += users
            if generated:
                self.stdout.write(f"Senha das contas DEMO: {generated}")
        self.stdout.write(self.style.SUCCESS(f"Seed concluído: {created} registro(s) criado(s)."))
