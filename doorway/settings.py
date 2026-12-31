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
            lines = path.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line in lines:
            key, sep, value = line.partition("=")
            # TextEdit can turn typed quotes curly, so strip those as well.
            value = value.strip().strip("'\"\u2018\u2019\u201c\u201d").strip()
            if sep and key.strip() == name and value:
                return value
    return default
