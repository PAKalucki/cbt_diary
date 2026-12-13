import json
import secrets
from uuid import uuid4

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.utils import timezone

from diary.feelings import count_label
from diary.models import Entry, Vault
from diary.vault import Damaged, unseal, verify


def record(**changes):
    return {
        "id": str(uuid4()),
        "revision": "0",
        "day": "2026-01-19",
        "clock": "14:12",
        "note": "Prywatna treść testowa",
        "feelings": json.dumps(
            [{"code": "anger-2", "score": 6}, {"code": "calm-1", "score": 2}]
        ),
        **changes,
    }


def post(client, **changes):
    return client.post("/zapisz/", record(**changes))


def test_local_owner(vault, client, django_user_model):
    assert (
        "Ustaw hasło"
        in client.get("/odblokuj/", HTTP_HOST="127.0.0.1").content.decode()
    )

    def send(password):
        return client.post(
            "/odblokuj/",
            {"setup": "yes", "password": password, "again": password},
            HTTP_HOST="127.0.0.1",
        )

    assert send("tiny").status_code == 400
    assert send("Example diary passphrase!").status_code == 302
    assert client.post("/zablokuj/").status_code == 302
    assert send("Changed diary password!").status_code == 401
    assert django_user_model.objects.count() == 1


def test_login_rate_limit(owner, client):
    for _ in range(5):
        assert client.post("/odblokuj/", {"password": "wrong"}).status_code == 401
    assert client.post("/odblokuj/", {"password": "wrong"}).status_code == 429


def test_routes_and_csrf(owner, client, csrf_client):
    assert client.get("/healthz").content == b"ok"
    for path in ["/", "/historia/", "/sesja-terapii/", f"/wpis/{uuid4()}/"]:
        assert client.get(path).status_code == 302
    assert post(client).status_code == 401
    assert client.post(f"/usun/{uuid4()}/").status_code == 401
    csrf_client.force_login(owner)
    assert post(csrf_client).status_code == 403
    response = csrf_client.get("/")
    assert "no-store" in response["Cache-Control"]
    assert "unsafe-inline" not in response["Content-Security-Policy"]
    assert csrf_client.get("/zablokuj/").status_code == 405


def test_history_and_ciphertext(logged):
    assert (
        post(
            logged,
            flag="on",
            after='[{"code":"anger-2","score":0}]',
            thought="thought marker",
        ).status_code
        == 200
    )
    assert post(logged).status_code == 200
    rows = list(Entry.objects.all())
    assert len(rows) == 2 and rows[0].nonce != rows[1].nonce
    for row in rows:
        for term in (
            record()["note"],
            "2026-01-19",
            "anger-2",
            "thought marker",
            "Frustracja",
        ):
            assert term.encode() not in row.ciphertext
    page = logged.post(
        "/historia/", {"start": "2026-01-19", "end": "2026-01-19", "search": "zlosc"}
    )
    assert (
        len(page.context["page"]) == 2 and record()["note"].encode() not in page.content
    )
    assert not logged.post("/historia/", {"end": "2026-01-18"}).context["page"]
    flagged = logged.get("/sesja-terapii/").context["page"]
    assert len(flagged) == 1
    details = logged.get(f"/wpis/{flagged[0]['id']}/")
    assert details.context["initial"]["after"][0]["score"] == 0
    assert details.context["initial"]["thought"] == "thought marker"


def test_idempotence_and_revision(logged):
    form = record()

    def send(**kw):
        return logged.post("/zapisz/", form | kw)

    assert send().status_code == send().status_code == 200
    assert Entry.objects.count() == 1
    assert send(note="different").status_code == 409
    nonce = Entry.objects.get().nonce
    assert send(revision=1, note="edit").status_code == 200
    assert send(revision=1, note="edit").status_code == 200
    assert send(revision=1, note="loses edit").status_code == 409
    row = Entry.objects.get()
    assert row.nonce != nonce and row.revision == 2
    path = f"/usun/{row.pk}/"
    assert logged.post(path, {"revision": 2}).status_code == 409
    assert logged.post(path, {"revision": 1, "confirm": "yes"}).status_code == 409
    assert logged.post(path, {"revision": 2, "confirm": "yes"}).status_code == 200
    assert not Entry.objects.exists()
    assert send(revision=2).status_code == 409


@pytest.mark.parametrize(
    "bad",
    [
        "[]",
        '[{"score":0,"code":"fear-0"}]',
        '[{"score":true,"code":"unknown"}]',
        '[{"score":9,"code":"other","label":" "}]',
        '[{"score":8,"code":"missing"}]',
        "null",
        "xxx",
    ],
)
def test_invalid(logged, bad):
    assert post(logged, feelings=bad).status_code == 400
    assert not Entry.objects.exists()


def test_warsaw_times(logged):
    assert post(logged, day="2026-03-29", clock="02:30").status_code == 400
    autumn = {"day": "2026-10-25", "clock": "02:30"}
    assert post(logged, **autumn).status_code == 400
    for fold in ["0", "1"]:
        assert post(logged, **autumn, fold=fold).status_code == 200
    assert post(logged, day="2026-10-25", clock="00:04").status_code == 200
    page = logged.post("/historia/", {"start": "2026-10-25"}).context["page"]
    assert len(page) == 3 and [i["at"].fold for i in page] == [1, 0, 0]
    assert timezone.localtime(page[2]["at"]).hour == 0


def test_rotation_and_corruption(logged, vault):
    post(logged)
    (vault / "data-2.key").write_bytes(secrets.token_bytes(32))
    call_command("rotate_key", 2, backup_verified=True)
    row = Entry.objects.get()
    assert row.key_id == Vault.objects.get().key_id == 2
    assert unseal(row, verify()[1])["note"] == record()["note"]
    assert logged.get("/").status_code == 302
    row.pk = uuid4()
    with pytest.raises(Damaged):
        unseal(row, verify()[1])
    row = Entry.objects.get()
    row.ciphertext = b"x" + row.ciphertext
    with pytest.raises(Damaged):
        unseal(row, verify()[1])
    (vault / "data-2.key").write_bytes(secrets.token_bytes(32))
    with pytest.raises(Damaged):
        verify()
    (vault / "data-2.key").unlink()
    with pytest.raises(ImproperlyConfigured):
        verify()


def test_plural():
    assert [count_label(i) for i in [0, 1, 2, 12, 22]] == [
        "0 wpisów",
        "1 wpis",
        "2 wpisy",
        "12 wpisów",
        "22 wpisy",
    ]


def test_vocabulary_preserves_codes():
    from diary.feelings import GROUPS, LABELS, normalized

    original = {
        "surprise": ["Zaskoczenie", "Zdziwienie", "Oszołomienie", "Ciekawość"],
        "anger": ["Złość", "Irytacja", "Frustracja", "Gniew"],
        "disgust": ["Wstręt", "Niechęć", "Odraza", "Obrzydzenie"],
        "shame": ["Wstyd", "Zakłopotanie", "Zażenowanie", "Zawstydzenie"],
        "sadness": ["Smutek", "Żal", "Tęsknota", "Przygnębienie"],
        "fear": ["Lęk", "Niepokój", "Obawa", "Panika"],
        "calm": ["Spokój", "Ulga", "Odprężenie", "Zadowolenie"],
        "joy": ["Radość", "Zachwyt", "Duma", "Wdzięczność"],
    }
    for family, words in original.items():
        assert GROUPS[family][:4] == words
        assert len(GROUPS[family]) >= 9
    assert len({normalized(v) for v in LABELS.values()}) == len(LABELS)
