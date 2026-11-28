from django.core.management.base import BaseCommand

from apps.core.services_privacy import purge_expired


class Command(BaseCommand):
    help = "Apaga definitivamente casais desvinculados e contas excluídas após o prazo de retenção."

    def handle(self, *args, **options):
        couples, users = purge_expired()
        self.stdout.write(f"purged couples={couples} users={users}")
