"""Configuration loader for Jarvis Voice Assistant."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_file(env_path: Path) -> None:
    """Load simple KEY=VALUE entries from a .env file if present."""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class Config:
    """Runtime configuration for Jarvis."""

    assistant_name: str = "Jarvis"
    wake_word: str = "jarvis"
    speech_rate: int = 175
    volume: float = 0.95
    voice_gender: str = "male"
    listen_timeout: int = 5
    phrase_time_limit: int = 10
    language: str = "en-IN"
    notes_file: Path = BASE_DIR / "notes.txt"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"


def load_config(
    *,
    env_file: Path | None = None,
    assistant_name: str | None = None,
    wake_word: str | None = None,
) -> Config:
    """Build a Config object from environment variables and optional overrides."""
    _load_dotenv_file(env_file or BASE_DIR / ".env")

    def _int_env(name: str, default: int) -> int:
        raw = os.getenv(name)
        if not raw:
            return default
        try:
            return int(raw)
        except ValueError:
            return default

    def _float_env(name: str, default: float) -> float:
        raw = os.getenv(name)
        if not raw:
            return default
        try:
            return max(0.0, min(1.0, float(raw)))
        except ValueError:
            return default

    resolved_name = (assistant_name or os.getenv("ASSISTANT_NAME") or "Jarvis").strip()
    resolved_wake = (wake_word or os.getenv("WAKE_WORD") or resolved_name).strip().lower()
    notes_path = os.getenv("NOTES_FILE")

    return Config(
        assistant_name=resolved_name,
        wake_word=resolved_wake,
        speech_rate=_int_env("SPEECH_RATE", 175),
        volume=_float_env("SPEECH_VOLUME", 0.95),
        voice_gender=(os.getenv("VOICE_GENDER") or "male").strip().lower(),
        listen_timeout=_int_env("LISTEN_TIMEOUT", 5),
        phrase_time_limit=_int_env("PHRASE_TIME_LIMIT", 10),
        language=(os.getenv("SPEECH_LANGUAGE") or "en-IN").strip(),
        notes_file=Path(notes_path) if notes_path else BASE_DIR / "notes.txt",
        gemini_api_key=(os.getenv("GEMINI_API_KEY") or "").strip() or None,
        gemini_model=(os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip(),
    )
