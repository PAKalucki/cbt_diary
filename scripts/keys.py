"""Create new, never overwrite. Store separately from the database."""

import argparse
import os
import secrets
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument("--next", type=int, help="Generate only this additional data key")
args = parser.parse_args()
os.umask(0o077)
args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
if not args.next:
    if any(args.directory.iterdir()):
        parser.error("Choose an empty directory")
    with (args.directory / "signing.key").open("x") as stream:
        stream.write(secrets.token_hex(48))
with (args.directory / f"data-{args.next or 1}.key").open("xb") as stream:
    stream.write(secrets.token_bytes(32))
print("Save an offline copy of the data key before using the diary.")
