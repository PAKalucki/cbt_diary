import secrets

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from diary.models import Entry, Vault
from diary.vault import cipher, seal, unseal, verify


class Command(BaseCommand):
    help = "Offline only. Re-encrypt the diary using a new provisioned data key."

    def add_arguments(self, parser):
        parser.add_argument("number", type=int)
        parser.add_argument("--backup-verified", action="store_true", required=True)

    @transaction.atomic
    def handle(self, *args, number, **opts):
        old_id, old = verify()
        if number <= old_id or secrets.compare_digest(
            (settings.KEYS / f"data-{number}.key").read_bytes(),
            (settings.KEYS / f"data-{old_id}.key").read_bytes(),
        ):
            raise CommandError("Use a new key and higher number.")
        new = cipher(number)
        marker = Vault.objects.get(pk=1)
        for pk in list(Entry.objects.values_list("pk", flat=True)):
            row = Entry.objects.get(pk=pk)
            data = unseal(row, old)
            row.revision += 1
            seal(row, data, number, new)
            row.save()
        marker.revision += 1
        seal(marker, "diary-v1", number, new)
        marker.save()
        verify()
        Session.objects.all().delete()
        self.stdout.write("Key rotated. Retain the previous key for old backups.")
