"""Private, throwaway instances only. Never accept a URL for a real diary."""

import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]


class ComposeDiary:
    def __init__(self):
        self._project = f"diary-e2e-{uuid4().hex}"
        self.password = secrets.token_urlsafe(24)

    def compose(self, *args):
        return subprocess.run(
            [
                "docker",
                "compose",
                "--project-name",
                self._project,
                "--env-file",
                os.devnull,
                "-f",
                "compose.yml",
                *args,
            ],
            cwd=ROOT,
            env={**os.environ, "DIARY_PORT": "0"},
            text=True,
            stdout=subprocess.PIPE,
            check=True,
        ).stdout.strip()

    def start(self, *, recreate=False):
        self.compose(
            "up",
            "--wait",
            "--wait-timeout",
            "90",
            *(["--no-build", "--force-recreate"] if recreate else ["--build"]),
        )
        address = self.compose("port", "diary", "8000")
        host, port = address.rsplit(":", 1)
        assert host == "127.0.0.1" and int(port) > 0
        self.url = "http://" + address

    def sign_in(self, page, *, setup=False):
        page.goto(self.url)
        page.locator("[name=password]").fill(self.password)
        if setup:
            page.locator("[name=again]").fill(self.password)
        else:
            expect(page.locator("[name=again]")).to_have_count(0)
        page.get_by_role(
            "button", name="Ustaw hasło i otwórz" if setup else "Odblokuj"
        ).click()
        expect(page.locator("#editor")).to_be_visible()


@pytest.fixture
def diary():
    app = ComposeDiary()
    try:
        app.start()
        yield app
    finally:
        # Only this UUID-scoped project owns these synthetic data and key volumes.
        app.compose("down", "--volumes", "--rmi", "local", "--timeout", "5")


@pytest.fixture
def browsers():
    with sync_playwright() as pw:
        yield pw


@pytest.fixture
def laptop(browsers):
    browser = browsers.chromium.launch(executable_path=os.getenv("CHROMIUM_BIN"))
    try:
        yield browser.new_context(viewport={"width": 1366, "height": 768}).new_page()
    finally:
        browser.close()


@pytest.fixture
def phone(browsers):
    browser = browsers.webkit.launch(executable_path=os.getenv("WEBKIT_BIN"))
    try:
        yield browser.new_context(**browsers.devices["iPhone 13"]).new_page()
    finally:
        browser.close()
