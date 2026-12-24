"""Create the local Compose settings once. Never replace a user's secrets."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
config = (root / ".env.example").read_text(encoding="utf-8")
try:
    fd = os.open(root / ".env", os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
except FileExistsError:
    print("Existing .env preserved")
else:
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(
            config.replace(
                "POSTGRES_PASSWORD=\n", f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n"
            )
        )
    print("Created local .env")
