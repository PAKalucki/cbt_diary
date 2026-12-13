"""Exercise the actual Django UI with a throwaway database and disposable keys."""

import os
import secrets
from urllib.parse import urlparse

import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize(
    ("engine_name", "device"),
    [
        ("chromium", "laptop"),
        ("webkit", "laptop"),
        ("webkit", "iPhone SE"),
        ("webkit", "iPhone 13"),
        ("webkit", "iPhone 16 Pro Max"),
    ],
)
def test_checkin(live_server, vault, engine_name, device):
    with sync_playwright() as pw:
        mobile = device != "laptop"
        engine = getattr(pw, engine_name)
        binary = os.environ.get(f"{engine_name.upper()}_BIN")
        browser = engine.launch(executable_path=binary)
        width, height = (1366, 768) if engine_name == "chromium" else (1440, 900)
        viewport = {"viewport": {"width": width, "height": height}}
        if mobile:
            viewport = pw.devices[device]
        page = browser.new_page(**viewport, timezone_id="America/New_York")
        page.set_default_timeout(5000)
        problems = []
        page.on("pageerror", lambda e: problems.append(e.message))
        page.on(
            "request",
            lambda r: (
                problems.append(r.url)
                if not r.url.startswith(live_server.url + "/")
                else None
            ),
        )
        page.on(
            "console",
            lambda msg: (
                problems.append(msg.text)
                if "Content Security Policy" in msg.text
                else None
            ),
        )

        def click(label):
            button = page.get_by_role("button", name=label, exact=True)
            button.tap() if mobile else button.click()

        def fits():
            assert (
                page.evaluate("document.documentElement.scrollWidth")
                <= page.viewport_size["width"]
            )

        password = secrets.token_urlsafe(24)
        page.goto(live_server.url)
        fits()
        page.locator("[name=password]").fill(password)
        page.locator("[name=again]").fill(password)
        click("Ustaw hasło i otwórz")
        expect(page.locator(".sector")).to_have_count(8)
        fits()
        if mobile:
            click("Spokój")
        else:
            page.get_by_role("button", name="Spokój", exact=True).press("Enter")
        primary = page.locator("#primary-picker")
        expect(primary.locator(".choices button:visible")).to_have_count(6)
        primary.locator(".more").click()
        expect(primary.locator(".choices button:visible")).to_have_count(11)
        click("Błogość")
        primary.locator(".more").click()
        expect(primary.locator("[data-code=calm-8]")).to_be_visible()
        fits()
        click("Ulga")
        click("6")
        if mobile:
            original = page.viewport_size
            page.set_viewport_size(
                {"width": original["height"], "height": original["width"]}
            )
            fits()
            expect(page.locator("#primary-picker .score")).to_have_text("6 / 10")
            page.set_viewport_size(original)
        click("＋ Dodaj kolejną emocję")
        click("Lista")
        page.locator("#list input").fill("zlosc")
        click("Złość")
        click("Irytacja")
        click("3")
        page.locator(".note summary").click()
        text = "Próba ąęść <b>tylko tekst</b>"
        page.locator("[name=note]").fill(text)
        page.locator("[name=flag]").check()
        fits()

        # Simulate a lost acknowledgement after a real commit.
        def drop_response(route):
            route.fetch()
            route.abort()

        page.route("**/zapisz/", drop_response, times=1)
        click("Zapisz wpis")
        expect(page.locator("#form-error")).to_be_visible()
        expect(page.locator("[name=note]")).to_have_value(text)
        click("Zapisz wpis")
        expect(page.locator(".entry")).to_have_count(1)
        expect(page.locator(".entry")).to_contain_text("Ulga 6/10")
        expect(page.locator(".entry")).to_contain_text("Irytacja 3/10")
        click("Smutek")
        primary.locator(".more").click()
        click("Poczucie odrzucenia")
        click("4")
        click("Zapisz wpis")
        expect(page.locator(".entry")).to_have_count(2)
        expect(page.locator(".entries")).to_contain_text("Poczucie odrzucenia 4/10")
        fits()
        page.locator('nav a[href="/sesja-terapii/"]').click()
        expect(page.locator(".entry")).to_have_count(1)
        page.locator(".entry").click()
        expect(page.locator("[name=note]")).to_have_value(text)
        page.locator(".cbt summary").click()
        page.locator("[name=thought]").fill("Przykładowa myśl")
        page.locator(".repeat button").first.click()
        page.locator("#reassessment .more").click()
        click("Wyciszenie")
        fits()
        page.locator("#reassessment [data-code=calm-1]").click()
        click("0")
        fits()
        click("Zapisz zmiany")
        expect(page.locator(".filters")).to_be_visible()
        fits()
        page.locator("[name=search]").fill("zlosc")
        click("Filtruj")
        expect(page.locator(".entry")).to_have_count(1)
        assert not urlparse(page.url).query
        page.locator(".entry").click()
        expect(page.locator("#reassessment .chosen")).to_contain_text("Ulga 0/10")
        expect(page.locator("[name=thought]")).to_have_value("Przykładowa myśl")
        fits()
        page.once("dialog", lambda d: d.accept())
        click("Usuń wpis")
        expect(page.locator(".filters")).to_be_visible()
        expect(page.locator(".entry")).to_have_count(1)
        click("Zablokuj")
        expect(page.locator("[name=password]")).to_be_visible()
        page.go_back()
        expect(page.locator(".entry:visible")).to_have_count(0)
        assert not problems
        browser.close()
