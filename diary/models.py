from django.db import models


class Sealed(models.Model):
    revision = models.PositiveBigIntegerField(default=1)
    version = models.PositiveSmallIntegerField(default=1)
    key_id = models.PositiveIntegerField()
    nonce = models.BinaryField(max_length=12)
    ciphertext = models.BinaryField()

    class Meta:
        abstract = True


class Entry(Sealed):
    id = models.UUIDField(primary_key=True, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["key_id", "nonce"], name="unique_entry_nonce"
            )
        ]


class Vault(Sealed):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1)


class LoginLimit(models.Model):
    failures = models.PositiveIntegerField(default=0)
    last = models.DateTimeField(null=True)
