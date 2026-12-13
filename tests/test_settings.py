import runpy
import secrets
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

SETTINGS = Path(__file__).resolve().parents[1] / "config/settings.py"


@pytest.fixture
def production(monkeypatch, tmp_path):
    (tmp_path / "signing.key").write_text(secrets.token_hex(48))
    monkeypatch.setenv("DIARY_KEYS", str(tmp_path))
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings")
    monkeypatch.delenv("DIARY_LOCAL", raising=False)
    monkeypatch.delenv("DIARY_HOST", raising=False)


def test_single_https_host(production, monkeypatch):
    monkeypatch.setenv("DIARY_HOST", "Diary.Example.org")
    settings = runpy.run_path(str(SETTINGS))
    assert settings["ALLOWED_HOSTS"] == ["diary.example.org"]
    assert settings["SESSION_COOKIE_SECURE"] and settings["CSRF_COOKIE_SECURE"]


@pytest.mark.parametrize(
    "host",
    [
        None,
        "",
        "*",
        ".example.org",
        "*.example.org",
        "diary.example.org,other.example.org",
        "https://diary.example.org",
        "diary.example.org:443",
        "diary.example.org/path",
        "diary..example.org",
        "127.0.0.1",
    ],
)
def test_invalid_production_host(production, monkeypatch, host):
    if host is not None:
        monkeypatch.setenv("DIARY_HOST", host)
    with pytest.raises(ImproperlyConfigured, match="DIARY_HOST"):
        runpy.run_path(str(SETTINGS))
