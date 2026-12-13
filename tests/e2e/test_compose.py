"""Playwright scenarios against the real image, password hasher and SQLite files."""

import secrets

from playwright.sync_api import expect


def save_note(page, text):
    page.get_by_role("button", name="Radość", exact=True).click()
    page.get_by_role("button", name="7", exact=True).click()
    page.locator(".note summary").click()
    page.locator("[name=note]").fill(text)
    page.get_by_role("button", name="Zapisz wpis").click()
    expect(page.locator(".entry")).to_have_count(1)


def test_phone_and_laptop_preserve_concurrent_edits(diary, phone, laptop):
    diary.sign_in(phone, setup=True)
    save_note(phone, "Syntetyczny wpis z telefonu")
    diary.sign_in(laptop)
    for page in [laptop, phone]:
        page.locator(".entry").click()
        expect(page.locator("[name=note]")).to_have_value("Syntetyczny wpis z telefonu")

    laptop.locator(".cbt summary").click()
    laptop.locator("[name=thought]").fill("Myśl zapisana na laptopie")
    laptop.locator("[name=flag]").check()
    laptop.get_by_role("button", name="Zapisz zmiany").click()
    expect(laptop.locator(".entry")).to_contain_text("Do omówienia")

    # The open phone form still has the old revision. Its draft must survive.
    phone.locator("[name=note]").fill("Niezapisany szkic")
    with phone.expect_response("**/zapisz/") as result:
        phone.get_by_role("button", name="Zapisz zmiany").tap()
    assert result.value.status == 409
    expect(phone.locator("#form-error")).to_contain_text("Wpis został zmieniony")
    expect(phone.locator("[name=note]")).to_have_value("Niezapisany szkic")

    review = phone.context.new_page()
    review.goto(diary.url + "/sesja-terapii/")
    review.locator(".entry").click()
    expect(review.locator("[name=thought]")).to_have_value("Myśl zapisana na laptopie")
    expect(review.locator("[name=note]")).to_have_value("Syntetyczny wpis z telefonu")


def test_recreated_container_keeps_encrypted_entries(diary, laptop):
    diary.sign_in(laptop, setup=True)
    marker = "Próba szyfrowania " + secrets.token_hex(16)
    save_note(laptop, marker)
    laptop.get_by_role("button", name="Zablokuj").click()
    expect(laptop.locator("[name=password]")).to_be_visible()

    # Scan storage inside the disposable container. Do not copy DB or key files out.
    diary.compose(
        "exec",
        "-T",
        "diary",
        "python",
        "-c",
        "from pathlib import Path; import sys; "
        "files = list(Path('/data').glob('diary.sqlite3*')); "
        "assert files and all(sys.argv[1].encode() not in f.read_bytes() for f in files)",
        marker,
    )
    assert marker not in diary.compose("logs", "--no-color", "diary")
    diary.start(recreate=True)
    laptop.goto(diary.url + "/historia/")
    laptop.locator("[name=password]").fill("nieprawidłowe hasło")
    laptop.get_by_role("button", name="Odblokuj").click()
    expect(laptop.get_by_role("alert")).to_contain_text("Nie udało się odblokować")
    expect(laptop.locator("body")).not_to_contain_text(marker)
    diary.sign_in(laptop)
    laptop.get_by_role("link", name="Historia", exact=True).click()
    laptop.locator(".entry").click()
    expect(laptop.locator("[name=note]")).to_have_value(marker)


def test_idle_warning_and_lock_across_tabs(diary, laptop):
    diary.sign_in(laptop, setup=True)
    other = laptop.context.new_page()
    other.goto(diary.url + "/historia/")
    expect(other.locator(".filters")).to_be_visible()
    # Install the clock before the editor initializes its local deadline.
    laptop.clock.install()
    laptop.goto(diary.url)
    laptop.clock.fast_forward("14:01")
    expect(laptop.locator("#extend")).to_be_visible()
    with laptop.expect_response("**/sesja/") as refreshed:
        laptop.locator("#extend").click()
    assert refreshed.value.status == 204
    expect(laptop.locator("#warning")).to_be_hidden()
    laptop.clock.fast_forward("01:01")
    expect(laptop.locator("#editor")).to_be_visible()
    laptop.clock.fast_forward("14:01")
    for page in [laptop, other]:
        expect(page.locator("[name=password]")).to_be_visible()
        expect(page.locator("#editor, .filters")).to_have_count(0)
    response = laptop.request.get(diary.url + "/historia/", max_redirects=0)
    assert response.status == 302
