"""API-Schlüssel finden. Der Schlüssel wird nie ausgegeben, geloggt oder in Workflows gespeichert."""

from __future__ import annotations

import os
from pathlib import Path

NODE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "gemini-3.5-flash-lite"


def _read_env_file(path: Path) -> dict:
    values = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        values[name] = value.strip().strip('"').strip("'")
    return values


def get_api_key(env=None, env_file: Path | None = None) -> str | None:
    """Reihenfolge: Umgebungsvariable GEMINI_API_KEY, dann .env im Ordner des Nodes."""
    env = os.environ if env is None else env
    key = (env.get("GEMINI_API_KEY") or "").strip()
    if key:
        return key
    key = (_read_env_file(env_file or NODE_DIR / ".env").get("GEMINI_API_KEY") or "").strip()
    return key or None
