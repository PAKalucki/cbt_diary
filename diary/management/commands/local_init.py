from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from diary.models import Entry, Vault
from diary.vault import cipher, seal, verify


class Command(BaseCommand):
    help = "Initialize only the empty loopback installation."

    @transaction.atomic
    def handle(self, *args, **opts):
        if not settings.LOCAL:
            raise CommandError("Only available on the local server")
        if not Vault.objects.exists():
            if Entry.objects.exists() or get_user_model().objects.exists():
                raise CommandError("Missing encryption marker. Restore the backup.")
            marker = Vault()
            seal(marker, "diary-v1", 1, cipher(1))
            marker.save(force_insert=True)
        verify()
