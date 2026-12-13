# Dziennik emocji

Implementation plan · 13 December 2026 · Single-user web app

**First release goal** — In the iPhone browser over Tailscale, unlock the diary, pick a feeling, rate its intensity and save in under 20 seconds after login. Later, open the same entry on a laptop, add a thought record if useful and mark it for discussion at the next therapy session.

[Try the Polish design preview](docs/check-in-preview.html) by opening the file locally. Select **Spokój → Ulga → 5**, add a second feeling, then save to see both in one row alongside two earlier entries. The preview has no login, server or storage. Reload to clear the sample changes.

The owner chose quick check-ins with optional CBT prompts, server-side encryption on a trusted Pi, and encrypted snapshots in the existing OneDrive rotation. The stack, vocabulary, timeouts, scales and host name below are proposed defaults. The Pi details come from the sibling checkout. Live settings and deployed versions still need verification.

## What goes into the diary

| Screen | Interaction |
| --- | --- |
| **Odblokuj** | One password field with password-manager support. Use a neutral page title and show no entry details before login. |
| **Nowy wpis** | Default to the current Warsaw date and time. Choose an emotion on the wheel, tap an intensity from 1 to 10, then **Zapisz wpis**. No preselected answer. Allow a short note, additional emotions with their own ratings and a **Do omówienia** flag. |
| **Dzisiaj** | Show one row per event, newest first. Show time, feelings and ratings. Reveal notes on opening the entry. Three entries at 08:15, 13:20 and 19:40 stay separate, even when two record the same feeling. |
| **Szczegóły wpisu** | Read, edit, add an optional **Zapis myśli** or delete with confirmation. Save the original feelings separately from any later reassessment. |
| **Historia / Do omówienia** | Browse by day or date range, filter by feeling or flag, and review selected entries on the owner's screen. Include a prominent **Zablokuj** action throughout. |

### Responsive use on iPhone and laptop

Use one responsive site with the same URL and data on both devices. Safari is the proposed iPhone baseline. Test the laptop layout with both Chromium and WebKit. Each device signs in independently. After a successful save, opening or refreshing history on the other device shows the committed version. Keep unsaved work on the current device only.

| Context | Layout and behavior |
| --- | --- |
| iPhone portrait | Stack the wheel, choices, intensity buttons and save action. Use two rows of five ratings, large tap targets and the list alternative. Keep controls within the [safe area](https://webkit.org/blog/7929/designing-websites-for-iphone-x/). Use at least 16 px for editable text, allow zoom and keep focused fields visible with the keyboard open. |
| iPhone landscape | Place the wheel beside the form when both fit. Allow vertical scrolling and fall back to a single column on short, narrow screens. Rotation must keep the selection, ratings and unsaved text. |
| Laptop | Put the wheel and form side by side, with a single row of ratings where space permits. Show the day underneath. Use keyboard navigation, visible focus, Enter or Space to select, and a readable line length for reflections. No hover-only actions. |

**Acceptance.** Exercise 320–440 CSS px portrait, landscape with browser controls visible, 1366×768 and 1440×900 laptop windows, a narrowed laptop window and 200% zoom. Require [reflow without horizontal scrolling](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) or clipped Polish text. Automate touch, mouse and keyboard flows with [Playwright](https://playwright.dev/docs/browsers). On a physical iPhone test the soft keyboard, password autofill, switching apps, locking, Back and a Wi-Fi to cellular change with Tailscale active. Save on the phone and finish a reflection on the laptop, then check the result on the phone. Also test a simultaneous edit on both devices.

### The wheel and Polish language

Use an original eight-sector wheel with clear text labels. Tapping a sector selects that broad family immediately and reveals a short list of more specific words. One extra tap can refine it. Preserve the rating while refining. Allow mixed feelings, an **Inne** option with a short custom label, and **Trudno powiedzieć** when no word fits. Treat the groups as navigation aids that can be adjusted with the owner.

| Family | Suggested details | Family | Suggested details |
| --- | --- | --- | --- |
| Radość | zachwyt, duma, wdzięczność | Smutek | żal, tęsknota, przygnębienie |
| Spokój | ulga, odprężenie, zadowolenie | Złość | irytacja, frustracja, gniew |
| Zaskoczenie | zdziwienie, oszołomienie, ciekawość | Wstręt | niechęć, odraza, obrzydzenie |
| Lęk | niepokój, obawa, panika | Wstyd | zakłopotanie, zażenowanie, zawstydzenie |

- Keep stable emotion IDs and a versioned Polish vocabulary. Renaming or retiring a choice must leave old entries readable. Keep custom words encrypted.
- Offer the same choices as a searchable list, including matches without diacritics such as `zlosc`. Support keyboard, screen reader, visible focus, selected marks and 44 px tap targets. Avoid color-only meaning. See [W3C on color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) and [touch target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html).
- Use `lang="pl"`, Polish labels, validation, confirmations, empty states and plural forms, e.g. **1 wpis**, **2 wpisy**, **5 wpisów**. Use 24-hour time, Monday-first calendars and Europe/Warsaw throughout, even on a phone set to another zone. Show the zone while editing.

### Optional CBT reflection

Keep the save button available without opening any prompts. Allow unfinished reflections and later edits. Use plain, non-judgmental Polish and make every answer optional.

| Part | Prompt |
| --- | --- |
| Situation | Co się wydarzyło? |
| Initial feelings | Jakie emocje pojawiły się wtedy? Use the saved emotions and intensities. |
| Automatic thought | Co przychodzi mi do głowy w tej sytuacji? |
| Evidence | Jakie fakty przemawiają za tą myślą? Jakie fakty jej przeczą? |
| Alternative | Jak jeszcze mogę spojrzeć na tę sytuację? |
| Reassessment | Co czuję teraz? Allow a new set of feelings and ratings, including 0 for a feeling that has passed. An empty field means unanswered. |

**Design evidence.** [Daylio](https://daylio.net/best-time-to-track-mood/) supports repeated check-ins through the day. [Feeling Wheel](https://feelingwheel.app/) moves from a broad group to specific words and allows several feelings in one entry. The [NHS thought record](https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/self-help-cbt-techniques/thought-record/) informs the optional questions. The Polish [CBT Toolkit](https://github.com/Konstantysz/cbt-toolkit-app) provides a useful example of rating emotions before and after reflection. [CBT Workbook](https://github.com/je573r/cbt-workbook) demonstrates self-hosted mood tracking and thought records. These are interaction references only. The proposed app uses its own wording, code and wheel.

**Later, if useful** — A selected-entry print view with explicit plaintext warning, editable vocabulary and a simple frequency chart. Keep therapist accounts, sharing links, AI interpretation, assessments, streaks, reminders, attachments and offline device copies outside the first release.

## Architecture

```text
Owner's phone or laptop
    │ Tailscale grant to one named identity + HTTPS
    ▼
svc:notes  →  Pi Tailscale Serve  →  127.0.0.1:8092
                                        │
                              Docker / linux/arm64
                              Gunicorn + Django
                                 │         └── read-only key files
                                 ▼
                        SQLite with encrypted entries
                                 │ consistent snapshot, encrypted with age
                                 ▼
                    Daily homelab archive → weekly OneDrive copy
```

Use a single Django 5.2 LTS application, server-rendered forms, local CSS and a small JavaScript enhancement for the wheel. Use the latest supported patch at build time, lock dependencies and pin the ARM64-compatible Python base by tag and digest. Django provides authentication, CSRF protection, forms, migrations and localization. SQLite suits the expected single writer. No separate frontend deployment, external fonts, analytics or cloud API is needed. See [Django support windows](https://www.djangoproject.com/download/) and the [deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

### Entry storage and reliability

- One row per entry. Use a random UUID minted once per new form, revision, format version, key ID, nonce and ciphertext with authentication tag. Never make the day or timestamp unique. Use the same UUID on a retry. Return success for an identical replay and a Polish conflict message for a different payload. Check the revision atomically on edits and deletes to prevent silent overwrites between devices.
- Encrypt a versioned JSON object containing the event instant in UTC, original zone and offset, created and edited times, vocabulary version, feelings and ratings, note, discussion flag and optional reflection with its own ratings. Group by local event date. Reject nonexistent spring times and ask which offset applies to ambiguous autumn times. Allow backdating and keep the original event time when adding a reflection.
- Start with in-memory decryption and filtering on authenticated requests. Return only the visible page. Benchmark 10,000 synthetic records on ARM64 before adding any date index. Target under one second for a warm history request. If needed, use an encrypted summary per entry so long notes can stay unopened. Avoid persistent plaintext search indexes.
- Persist after explicit save. Display **Zapisano** only after commit. If the connection drops, retain the form in memory while unlocked, show **Nie zapisano. Spróbuj ponownie.** and retry with the same ID. Warn before leaving with unsaved edits or timing out. No browser storage or background sync. Unsaved text can be lost when closing or locking.

### Access and encryption

1. **Owner only.** Create one local account via an interactive management command before enabling the route. Disable registration, web admin and email reset. Hash passwords with Django's [Argon2id hasher](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/#using-argon2-with-django). Benchmark on the Pi and throttle login attempts with bounded backoff and generic errors. Local password reset revokes sessions and leaves the content key unchanged.
2. **Sessions.** Require authentication for all diary routes. Allow only the login page, local static assets and a content-free health response before login. Use server-side sessions, host-only Secure, HttpOnly, SameSite cookies, CSRF checks on all writes and logout, strict host validation and a 15-minute server-side idle timeout. Allow an active editor to extend the session before lock. Mask on backgrounding, clear the view on lock and recheck on return or browser history navigation. Follow [Django security guidance](https://docs.djangoproject.com/en/5.2/topics/security/) and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
3. **Content.** Encrypt before calling the ORM with [AES-256-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM) from `cryptography`. Use a fresh cryptographically random 96-bit nonce for every write, enforce uniqueness per key and bind the UUID, revision, key ID and format version as associated data. Verify a known encrypted marker at startup. An absent or wrong key must stop startup. Report authentication failures safely, preserve affected rows and never replace them with blanks.
4. **Keys.** Provision a random 32-byte data key and independent Django signing secret as restricted files under `/etc/feelings-diary/`. Mount read-only for the dedicated service UID. Keep a verified offline copy of every needed data key, separate from the Pi and archives. Never generate replacements on restart. Rotate via a tested management command with a verified backup and old keys retained for older snapshots. Follow [OWASP key separation](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html#separation-of-keys-and-data).
5. **Leak prevention.** Disable debug and request-body logging. Keep notes, search terms and emotions out of URLs, logs, metrics, errors and session data. Use template escaping, same-origin assets, a restrictive Content Security Policy, frame protection, no-referrer and `Cache-Control: no-store` on sensitive responses. Disable core dumps and check host swap handling. Test with distinctive synthetic text.

**Trust boundary.** A database copy exposes row counts, sizes, revisions, authentication hashes and session metadata. Diary text, timestamps and emotions are encrypted. The running Pi, root, privileged host monitoring tools and anyone with the data key and database can read entries. Theft of the whole Pi may expose both. An unlocked browser can display plaintext. Encryption alone does not detect deletion or rollback of the entire database.

## Raspberry Pi integration

Keep application code, Dockerfile, migration and backup commands, tests and a synthetic local Compose example here. Make deployment changes separately in [the Pi repository](../raspberrypi/README.md). Never send real entries through development, tests or CI.

| Area in `../raspberrypi` | Proposed change |
| --- | --- |
| `terraform/{variables,main,outputs}.tf` | Create `svc:notes` on TCP 443. Use a neutral name because public certificates can disclose [hostnames](https://tailscale.com/docs/how-to/set-up-https-certificates). Export its name and URL, update the example policy and check whether an override replaces the entire services map. |
| Tailnet policy | Exclude the new key from `standard_service_names` before granting only the owner's explicit identity. Require that identity when enabled. The current ordinary grant includes all members and `tag:homelab`. Check for broader overlapping rules and the legacy wildcard. Add [policy tests](https://tailscale.com/docs/features/tailscale-services) for owner access and denial to an unrelated member and host tag. [Grants are additive](https://tailscale.com/docs/solutions/host-private-server-docker). |
| `group_vars/raspberrypis.yml`, `playbooks/site.yml`, `playbooks/tasks/feelings-diary-*.yml` | Default off. Add a `feelings-diary` tag covering preflight, image pull, storage, migration, health, backup and route. Pin a reviewed Docker Hub release from [GitHub Actions](.github/workflows/ci.yml) by tag and digest. Verify its ARM64 manifest before rollout. Preserve data and keys on redeploy. Keep secrets out of Terraform, Compose environment values, build inputs and Ansible logs. |
| `templates/compose.yml.j2` | Bind only `127.0.0.1:8092:8000` after checking port availability and [Docker's loopback publishing caveat](https://docs.docker.com/engine/network/port-publishing/). Use a dedicated bridge, non-root UID, read-only root, bounded tmpfs, no capabilities, no new privileges and restart on boot. Mount `/var/lib/feelings-diary/` for SQLite outside the homelab archive tree. Healthcheck tests DB readability and key validity without revealing details. |
| `templates/tailscale-serve-homelab.service.j2` | Add a service-mode-only HTTPS route to loopback. Preserve boot ordering after `tailscale-online.target` and retries. Follow the [targeted route pattern](../raspberrypi/playbooks/tasks/exilium-route.yml) to add one service without a global Serve reset. Verify the external host and HTTPS scheme at Django, trusting only sanitized proxy information. No LAN listener, Caddy route, Cloudflare tunnel or Funnel. |
| `terraform/outputs.tf`, `templates/prometheus.yml.j2`, Grafana variables | The generated TailVIP probe map currently includes every service. Exclude this one from shared Blackbox probes so the Pi tag gets no diary grant. Monitor container health, snapshot age and the presence of the specific Serve route locally. Test actual HTTPS from an owner's device on deployment and after reboot. This leaves an external reachability check manual until an owner-side probe exists. |

### Backup and recovery

The checked-in defaults archive `/opt/homelab` at 03:15 to `/mnt/predator/backup` with seven days of local retention. Sunday at 04:15 rclone selects the newest archive and retains three on OneDrive. Aim for at most a day of lost changes locally or a week offsite when jobs succeed. Deleted entries can remain in older encrypted copies and provider retention.

1. Generate a dedicated [age](https://github.com/FiloSottile/age) recipient offline. Give the Pi only the public recipient. Keep the private identity and a copy of the diary data key in a separately secured recovery kit. **Both are required for an archived restore.** Losing the app password is recoverable. Losing all copies of the data key is permanent.
2. Before each archive, use the [SQLite online backup API](https://www.sqlite.org/backup.html) into a restricted temporary location outside the archive tree. Check integrity, remove active sessions from the snapshot, then encrypt the entire snapshot with age. Require successful encryption to the pinned recipient and a nonempty output before atomic rename to `/opt/homelab/feelings-diary/backup/latest.sqlite3.age`. Use a host-side job with read access to the DB so the web process cannot rewrite backup history. Clean up temporary files even on failure. Never archive live database files, WAL, keys or unencrypted snapshots.
3. Update `templates/homelab-backup.sh.j2` and `scripts/backup.sh` for fresh snapshots. The scheduled job tolerates some tar read failures. Verify the archived member's digest against the new encrypted file before marking success. Fail visibly on missing, stale or partial snapshots. Prevent the rclone job from treating a stale archive as a fresh recovery point. Alert on failures and age without exposing entry counts or text.
4. Fix the existing helper in `tests/test_homelab_backup.py` first. A local render check left the Exilium Jinja block unresolved. Render with a real Jinja environment and test both features on and off, missing mount, snapshot failure, omitted archive member, concurrent writes and remote retention with a fake remote.
5. Before real use, restore synthetic entries from a local archive and an authorized OneDrive round trip into an isolated volume. Decrypt with the offline age identity, verify SQLite integrity, supply the matching diary key, rotate the signing secret, revoke sessions and reset the password if needed. Verify exact Polish text, times, ratings, flags and reflection fields, including a previously edited entry. Never restore over the active volume during a drill. Repeat after key changes and periodically.

## Delivery order and release checks

| Order | Work package | Acceptance gate |
| --- | --- | --- |
| 1 | Review the Polish preview on a phone. Set up Django, single-owner login, encrypted persistence and migrations. | A synthetic entry survives restart. Wrong or missing keys fail closed. Modified ciphertext and swapped rows are detected. Database, journal, logs and errors contain none of the synthetic diary text. |
| 2 | Build the responsive wheel, equivalent list, intensity, timeline and editing. | An owner can log one feeling in three taps after opening the form. Verify mixed feelings, same-minute entries, duplicate retry, concurrent edit conflict, deletion, Warsaw midnight and both DST transitions. Pass the iPhone and laptop checks above, keyboard-only navigation and a screen reader check. |
| 3 | Add the optional thought record and session review. | Returning later preserves original ratings. Test unanswered versus zero, filters, Polish plurals, a dropped connection and expiring sessions. Verify anonymous access fails, CSRF is enforced and browser Back after lock reveals no entry. |
| 4 | Build the hardened image, snapshot command and restore procedure. | Run tests on a disposable volume, inspect network requests for third parties, verify ARM64 startup and memory use, recover a snapshot without the original Pi and test a failed backup alert. |
| 5 | Prepare the isolated Pi service and access policy. | Render enabled and disabled configurations, check policy tests and inspect the whole Terraform diff. After explicit deployment approval, test real HTTPS from the owner's phone, denial from a non-owner and direct LAN isolation. Confirm repeat deployment changes nothing and existing routes survive reboot. |
| 6 | Run the synthetic offsite restore drill and launch. | Prove recovery and record only pass/fail evidence. Start with an empty production database and separately secured keys. Verify backup age after the first scheduled runs. |

### Validation commands for implementation

Run the app checks with synthetic settings and pinned dependencies. The [workflow](.github/workflows/ci.yml) also checks startup under ARM64 emulation before publishing. Deployment to the Pi remains a separate step.

```sh
uv sync --locked
DJANGO_SETTINGS_MODULE=config.test_settings uv run --locked python manage.py check
DJANGO_SETTINGS_MODULE=config.test_settings uv run --locked python manage.py makemigrations --check --dry-run
uv run --locked playwright install --only-shell chromium webkit
uv run --locked pytest -q
docker compose config --quiet
```

In the Pi repo the local Terraform CLI is 1.14.7, the module requires at least 1.5.0 and the lock selects `tailscale/tailscale` 0.29.1. State uses the HCP Terraform workspace `tailscale`. Verify its execution mode and runtime before planning. The module controls the **entire tailnet policy**. Limit the reviewed diff to one service, the policy and corresponding outputs. Stop on unrelated replacements, DNS, authentication or OAuth changes.

```sh
cd ../raspberrypi
./scripts/deploy.sh --syntax-check
python3 -m unittest discover -s tests -p 'test_homelab*backup*.py'
terraform -chdir=terraform fmt -check
terraform -chdir=terraform init -lockfile=readonly
terraform -chdir=terraform validate
terraform -chdir=terraform plan
```

For remote execution, the CLI plan is for inspection. Review the actual HCP run before approving it. For local execution save a private plan with `terraform -chdir=terraform plan -out="$PRIVATE_DIR/diary.tfplan"` after setting `PRIVATE_DIR` to an absolute, owner-only directory. Validate **rendered** Compose with `docker compose -f "$RENDERED_COMPOSE" config --quiet` and the rendered Serve unit with `systemd-analyze verify "$RENDERED_UNIT"`. After policy approval and application, refresh only the service output, then use the proposed targeted `./scripts/deploy.sh -K --tags feelings-diary` rollout. No apply or deployment belongs to this planning step.

**Rollback.** Take a verified encrypted snapshot before any migration. Remove only the new Serve route and its persistent configuration, stop the diary container and preserve the volume and keys. Revert to the previous image if schema-compatible. Otherwise restore into a separate volume, verify and reconcile later entries before switching. Revert access policy through a separately reviewed plan and recheck other services. Keep the revision, redacted check results, backup digest and restore outcome.
