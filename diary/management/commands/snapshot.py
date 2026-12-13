"""Stream a consistent snapshot directly into the local age process."""

import sqlite3
import sys
from contextlib import closing

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from diary.vault import verify


class Command(BaseCommand):
    help = "Pipe to age via scripts/backup.sh. Never write directly to disk."

    def handle(self, *args, **options):
        if sys.stdout.isatty():
            raise CommandError("Use scripts/backup.sh to encrypt a snapshot.")
        verify()
        uri = (settings.DATA / "diary.sqlite3").resolve().as_uri() + "?mode=ro"
        with (
            closing(sqlite3.connect(uri, uri=True)) as source,
            closing(sqlite3.connect(":memory:")) as target,
        ):
            source.backup(target)
            target.execute("PRAGMA secure_delete=ON")
            target.execute("DELETE FROM django_session")
            target.execute("DELETE FROM diary_loginlimit")
            target.commit()
            target.execute("VACUUM")
            if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise CommandError("Snapshot integrity check failed")
            sys.stdout.buffer.write(target.serialize())
