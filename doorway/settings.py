"""Optional settings, read from the environment first, then a git-ignored `.env`
file in this folder, then ~/.config/doorway/settings.env. Everything works with
no settings at all."""

import os
from pathlib import Path

ENV_FILES = [Path(__file__).resolve().parent.parent / ".env",
             Path.home() / ".config" / "doorway" / "settings.env"]


def get(name: str, default: str = "") -> str:
    """A blank value counts as unset, so it never hides one set further down."""
    if os.environ.get(name, "").strip():
        return os.environ[name].strip()
    for path in ENV_FILES:
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        # Older Windows tools save text as UTF-16 or in a local alphabet.
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
        for line in text.splitlines():
            key, sep, value = line.partition("=")
            # TextEdit can turn typed quotes curly, so strip those as well.
            value = value.strip().strip("'\"\u2018\u2019\u201c\u201d\ufffd").strip()
            if sep and key.strip() == name and value:
                return value
    return default
