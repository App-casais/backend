import getpass
import os
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.core.errors import AppError
from apps.core.models import AuditLog, User
from apps.core.security import hash_password


class Command(BaseCommand):
    help = "Cria conta admin. Senha via --password, env ADMIN_PASSWORD ou prompt."

    def add_arguments(self, parser):
        parser.add_argument("--email", default=os.environ.get("ADMIN_EMAIL"))
        parser.add_argument("--password", default=os.environ.get("ADMIN_PASSWORD"))
        parser.add_argument("--display-name", default="Admin")

    def handle(self, *args, **options):
        email = (options["email"] or "").strip().lower()
        if not email:
            raise CommandError("--email (or ADMIN_EMAIL) is required.")
        if User.objects.filter(email=email).exists():
            raise CommandError("Account already exists.")
        password = options["password"] or getpass.getpass("Password: ")
        try:
            password_hash = hash_password(password)
        except AppError as exc:
            raise CommandError(exc.message) from exc
        admin = User.objects.create(email=email, password_hash=password_hash, display_name=options["display_name"], role=User.Role.ADMIN,
                            birth_date=date(1970, 1, 1), terms_accepted_at=timezone.now())
        AuditLog.objects.create(actor=None, action="admin.create", target_type="User", target_id=str(admin.id))
        self.stdout.write(self.style.SUCCESS("Admin created."))
