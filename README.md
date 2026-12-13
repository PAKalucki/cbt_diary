# Dziennik emocji

Prywatny dziennik dla jednej osoby. Wybierz emocję na kole, oceń jej siłę i zapisz wpis. Później możesz wrócić do niego, uzupełnić zapis myśli i oznaczyć go do omówienia na sesji. Aplikacja działa w przeglądarce na telefonie i komputerze.

[Podgląd formularza](docs/check-in-preview.html) możesz otworzyć lokalnie bez uruchamiania aplikacji. Zawiera przykładowe wpisy i nie zapisuje zmian po odświeżeniu strony.

## Uruchomienie

Z katalogu repozytorium wykonaj polecenia poniżej.

```sh
docker compose up -d --build --wait
docker compose ps
```

Otwórz [dziennik na tym komputerze](http://127.0.0.1:8092/). Przy pierwszym uruchomieniu ustaw własne hasło, co najmniej 12 znaków. Pierwsza osoba z lokalnym dostępem może utworzyć konto. Po zakończeniu konfiguracji formularz tworzenia konta znika.

Dołączony plik Compose uruchamia aplikację w trybie lokalnym (`DIARY_LOCAL=1`). Nie udostępniaj tego trybu przez sieć ani przez tunel.

Poza trybem lokalnym aplikacja wymaga jednej nazwy hosta w `DIARY_HOST`, np. `diary.example.org`, bez protokołu, portu i ścieżki. Dostęp do serwera aplikacji powinien mieć wyłącznie serwer pośredniczący, który przyjmuje połączenia HTTPS i zachowuje nagłówek `Host`. W tym trybie konto tworzy się w terminalu poleceniem `python manage.py owner --init` po przygotowaniu kluczy i migracji bazy.

## Korzystanie

- Wybierz na kole emocję i jej siłę od 1 do 10. Możesz zapisać od razu albo doprecyzować wybór. Pod każdą grupą widać sześć słów. **Więcej słów** rozwija pozostałe. W widoku **Lista** można szukać bez polskich znaków, np. `zlosc`.
- **Dodaj kolejną emocję** zachowuje ocenę pierwszej. Dotknij wybranej emocji, żeby zmienić jej ocenę. **Inna emocja** pozwala wpisać własne określenie.
- Dotknij daty, aby zmienić czas zdarzenia. Wpisy są grupowane według czasu warszawskiego. Kilka wpisów może mieć tę samą godzinę i minutę.
- **Notatka** i **Zapis myśli** są opcjonalne. Wpis możesz uzupełnić później w **Historii**. Ocena po refleksji jest zapisywana osobno. Zero oznacza, że emocja minęła.
- Oznacz **Do omówienia na sesji**, aby łatwo znaleźć wpis podczas spotkania. Tylko właściciel ma dostęp do dziennika.
- Przed zamknięciem strony poczekaj na potwierdzenie zapisu. Blokada usuwa niezapisany tekst. Sesja wygasa po 15 minutach od ostatniego żądania. Przed blokadą można ją przedłużyć.

## Dane i odzyskiwanie

Wolumen `entries` zawiera bazę SQLite. Wolumen `keys` zawiera klucz szyfrujący i osobny sekret Django. Zachowaj oba wolumeny. Zatrzymanie przez `docker compose stop` zachowuje dane. **Nie używaj `docker compose down -v` ani czyszczenia wolumenów.**

Treść, czas zdarzenia i oceny są szyfrowane po stronie serwera za pomocą AES-256-GCM. Hasło jest haszowane przez Argon2id. Administrator komputera i osoby z dostępem do Dockera mogą odczytać bazę i klucze. Kopia samej bazy ujawnia m.in. liczbę i rozmiary wpisów oraz dane techniczne konta. Zmiana hasła nie zmienia klucza szyfrującego.

W razie utraty hasła właściciel komputera może je zresetować w terminalu. Polecenie wyloguje wszystkie sesje.

```sh
docker compose exec diary python manage.py owner
```

### Ręczna kopia

**Przed zapisaniem ważnych danych zabezpiecz osobną kopię klucza danych.** Na zaszyfrowanym nośniku poza repozytorium utwórz prywatny katalog. Wskaż go zmienną `RECOVERY_DIR`. Skopiuj do niego aktywny klucz. Początkowa wersja to `data-1.key`. Po rotacji zachowaj każdą wersję potrzebną do odtworzenia starszych kopii.

```sh
umask 077
docker compose cp diary:/keys/data-1.key "${RECOVERY_DIR:?}/data-1.key"
```

Utwórz osobną parę kluczy [age](https://github.com/FiloSottile/age) na zaufanym urządzeniu. Zachowaj klucz prywatny offline. Na komputerze z aplikacją zainstaluj narzędzie `age`. Przypisz publiczny klucz odbiorcy do `AGE_RECIPIENT` i wybierz istniejący katalog kopii poza repozytorium w `BACKUP_DIR`.

```sh
./scripts/backup.sh "${AGE_RECIPIENT:?}" "${BACKUP_DIR:?}/diary-$(date +%Y%m%d-%H%M%S).sqlite3.age"
```

Skrypt tworzy spójną kopię bazy w pamięci, usuwa dane sesji, sprawdza integralność i szyfruje wynik. Nie zawiera kluczy. Do odzyskania wpisów potrzebujesz **zarówno klucza prywatnego age, jak i właściwego klucza danych dziennika**. Zachowaj je poza katalogiem kopii. Lokalne kopie nie są uruchamiane automatycznie.

### Sprawdzenie odzyskiwania

Odtwarzaj do nowego prywatnego katalogu na bezpiecznym urządzeniu z Pythonem 3.12 lub 3.13, `uv` i `age`. Ustaw `SNAPSHOT` na ścieżkę kopii. W poniższym przykładzie katalog odzyskiwania zawiera prywatny klucz `identity.txt` oraz klucze danych. Baza po odszyfrowaniu kopii nadal zawiera zaszyfrowane wpisy.

```sh
set -eu
umask 077
restore="$(mktemp -d)"
mkdir "$restore/data" "$restore/keys"
age -d -i "${RECOVERY_DIR:?}/identity.txt" -o "$restore/data/diary.sqlite3" "${SNAPSHOT:?}"
cp "$RECOVERY_DIR"/data-*.key "$restore/keys/"
python3 -c 'import secrets; print(secrets.token_hex(48))' > "$restore/keys/signing.key"
export DIARY_LOCAL=1 DIARY_DATA="$restore/data" DIARY_KEYS="$restore/keys"
uv run --frozen python manage.py shell -c 'from diary.views import read_entries; read_entries(); print("Odczyt wpisów OK")'
```

Jeśli polecenie się powiedzie, możesz sprawdzić kopię na osobnym porcie przez `uv run --frozen gunicorn --bind 127.0.0.1:18093 --no-control-socket config.wsgi:application`. Nie zastępuj działającej bazy podczas testu. Po sprawdzeniu zabezpiecz lub usuń tymczasową kopię.

## Testy programistyczne

Potrzebujesz `uv`, Pythona 3.13 oraz Dockera z Compose. Testy korzystają z własnych baz i losowych kluczy. Możesz je uruchomić przy działającym dzienniku.

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked playwright install --only-shell chromium webkit
uv run --locked pytest -q
```

Na Ubuntu możesz dodać `--with-deps` do polecenia `playwright install`, aby [zainstalować biblioteki systemowe przeglądarek](https://playwright.dev/python/docs/ci).

- `uv run --locked pytest -q tests/test_diary.py` sprawdza logikę aplikacji i zabezpieczenia.
- `uv run --locked pytest -q tests/browser` sprawdza obsługę dziennika na serwerze testowym Django w Chromium i WebKit, w tym w widokach iPhone’a.
- `uv run --locked pytest -q tests/e2e` uruchamia Playwright z obrazem zbudowanym przez Compose. Sprawdza równoczesną edycję, blokadę kart po bezczynności i odczyt zaszyfrowanego wpisu po odtworzeniu kontenera. Każdy test ma własny projekt, losowy port lokalny i osobne wolumeny. Po teście Compose usuwa zasoby tego projektu.

Po zmianie zależności wykonaj `uv lock` i dodaj zaktualizowany `uv.lock` do repozytorium. Obraz i testy korzystają z tego samego pliku. Obraz pomija zależności programistyczne.

## GitHub Actions i Docker Hub

Przed pierwszym wysłaniem kodu na domyślną gałąź utwórz repozytorium w Docker Hub i wybierz jego widoczność. W repozytorium GitHub otwórz **Settings → Secrets and variables → Actions** i ustaw poniższe wartości.

| Nazwa | Rodzaj | Wartość |
| --- | --- | --- |
| `DOCKERHUB_USERNAME` | Secret | Nazwa użytkownika Docker Hub |
| `DOCKERHUB_TOKEN` | Secret | [Token dostępu Docker Hub](https://docs.docker.com/security/access-tokens/) z prawami odczytu i zapisu |
| `DOCKERHUB_REPOSITORY` | Variable, opcjonalna | Pełna nazwa bez adresu rejestru i tagu, np. `moje-konto/dziennik`. Domyślnie `<DOCKERHUB_USERNAME>/feelings-diary` |

[Workflow](.github/workflows/ci.yml) uruchamia kontrole kodu oraz testy Django i Playwright na AMD64. Następnie sprawdza start aplikacji i stan kontenera pod emulacją ARM64. Po udanych testach buduje obraz dla `linux/amd64` i `linux/arm64`.

| Zdarzenie | Publikacja w Docker Hub |
| --- | --- |
| Pull request lub ręczne uruchomienie | Bez publikacji i logowania do Docker Hub |
| Push na domyślną gałąź | `latest` i `sha-<pełny SHA commitu>` |
| Push tagu w formacie `v1.2.3` | `v1.2.3`, `1.2.3` i `sha-<pełny SHA commitu>`. Tag `latest` zostaje bez zmian |

[Dependabot](.github/dependabot.yml) sprawdza zależności Pythona (`uv`), obrazy bazowe w Dockerfile i akcje GitHub w poniedziałki o 06:00 czasu warszawskiego. Aktualizacje trafiają do przeglądu jako pull requesty.
