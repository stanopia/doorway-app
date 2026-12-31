import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch, tmp_path):
    """Tests never see the developer's own key."""
    from doorway import settings
    monkeypatch.setattr(settings, "ENV_FILES", [tmp_path / ".env", tmp_path / "settings.env"])
    for name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(name, raising=False)
