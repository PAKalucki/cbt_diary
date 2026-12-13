import secrets
from urllib.parse import urlencode

import pytest
from django.core.management import call_command
from django.test import Client


@pytest.fixture
def vault(settings, tmp_path, db):
    settings.LOCAL = True
    settings.KEYS = tmp_path
    (tmp_path / "data-1.key").write_bytes(secrets.token_bytes(32))
    call_command("local_init")
    return tmp_path


@pytest.fixture
def owner(vault, django_user_model):
    return django_user_model.objects.create_user(
        username="owner", password="Example password for testing 123"
    )


@pytest.fixture
def logged(owner, client):
    client.force_login(owner)
    return client


class FormClient(Client):
    def post(self, path, data=None, **kwargs):
        return super().post(
            path,
            urlencode(data or {}),
            content_type="application/x-www-form-urlencoded",
            **kwargs,
        )


@pytest.fixture
def client():
    return FormClient()


@pytest.fixture
def csrf_client():
    return FormClient(enforce_csrf_checks=True)
