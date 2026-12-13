"""One encrypted JSON document per entry. Never index the plaintext."""

import json
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .models import Vault


class Damaged(Exception):
    pass


def cipher(number):
    try:
        key = (settings.KEYS / f"data-{number}.key").read_bytes()
    except OSError:
        raise ImproperlyConfigured("Diary key unavailable") from None
    if len(key) != 32:
        raise ImproperlyConfigured("Diary key invalid")
    return AESGCM(key)


def context(row):
    return f"diary:{row._meta.model_name}:{row.pk}:{row.version}:{row.key_id}:{row.revision}".encode()


def seal(row, data, number, aes):
    row.key_id = number
    row.nonce = secrets.token_bytes(12)
    row.ciphertext = aes.encrypt(
        row.nonce, json.dumps(data, ensure_ascii=False).encode(), context(row)
    )


def unseal(row, aes):
    if row.version != 1:
        raise Damaged
    try:
        return json.loads(aes.decrypt(row.nonce, row.ciphertext, context(row)))
    except (InvalidTag, ValueError, TypeError):
        raise Damaged from None


def verify():
    try:
        marker = Vault.objects.get(pk=1)
    except Vault.DoesNotExist:
        raise ImproperlyConfigured(
            "Initialize or restore the diary before startup"
        ) from None
    aes = cipher(marker.key_id)
    if unseal(marker, aes) != "diary-v1":
        raise Damaged
    return marker.key_id, aes
