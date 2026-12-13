#!/bin/sh
set -eu
umask 077
if [ "${DIARY_LOCAL:-0}" = "1" ]; then
  if [ ! -s "$DIARY_DATA/diary.sqlite3" ]; then
    if [ -e "$DIARY_KEYS/signing.key" ]; then
      echo "Database missing. Restore the entries volume before starting." >&2
      exit 1
    fi
    python scripts/keys.py "$DIARY_KEYS"
  fi
  python manage.py migrate --noinput
  python manage.py local_init
fi
exec gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 3 --umask 077 --preload --no-control-socket --forwarded-allow-ips='' config.wsgi:application
