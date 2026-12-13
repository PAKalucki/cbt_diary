#!/usr/bin/env bash
# Only the encrypted snapshot crosses the local filesystem boundary.
set -euo pipefail
umask 077
recipient="${1:?Pass the public age recipient and an output path}"
destination="${2:?Choose a new .age output path}"
[[ "$recipient" == age1* && "$destination" == *.age ]]
command -v age >/dev/null
temporary="$(mktemp "${destination}.XXXXXX")"
trap 'unlink "$temporary"' EXIT
docker compose exec -T diary python manage.py snapshot | age -r "$recipient" > "$temporary"
test -s "$temporary"
ln -- "$temporary" "$destination"
echo "Encrypted snapshot saved to $destination"
