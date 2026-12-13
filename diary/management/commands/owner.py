from getpass import getpass

from django.contrib.auth import get_user_model, password_validation
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from diary.models import Entry, LoginLimit, Vault
from diary.vault import cipher, seal, verify


class Command(BaseCommand):
    help = "Initialize a new diary or reset the owner's password locally."

    def add_arguments(self, parser):
        parser.add_argument(
            "--init", action="store_true", help="Only for a new empty database"
        )

    def handle(self, *args, **opts):
        password = getpass("Nowe hasło (min. 12 znaków): ")
        if password != getpass("Powtórz hasło: "):
            raise CommandError("Hasła się różnią.")
        try:
            password_validation.validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        User = get_user_model()
        with transaction.atomic():
            if opts["init"]:
                if (
                    Vault.objects.exists()
                    or Entry.objects.exists()
                    or User.objects.exists()
                ):
                    raise CommandError("Dziennik już istnieje.")
                marker = Vault()
                seal(marker, "diary-v1", 1, cipher(1))
                marker.save(force_insert=True)
                owner = User(username="owner")
            else:
                verify()
                owner = User.objects.get(username="owner")
            owner.set_password(password)
            owner.save()
            Session.objects.all().delete()
            LoginLimit.objects.all().delete()
        self.stdout.write("Hasło ustawione. Wszystkie sesje zakończone.")
