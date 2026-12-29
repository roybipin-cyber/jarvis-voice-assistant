"""Optional Gemini AI brain for conversational fallback answers."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from jarvis.config import Config

logger = logging.getLogger(__name__)


class AIBrain:
    """Queries the Gemini REST API when an API key is configured."""

    def __init__(self, config: Config, *, timeout: int = 12) -> None:
        self.api_key = config.gemini_api_key
        self.model = config.gemini_model
        self.assistant_name = config.assistant_name
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def ask(self, prompt: str) -> str | None:
        """Return a concise voice-friendly response, or None if unavailable."""
        if not self.is_configured:
            return None

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "system_instruction": {
                "parts": [
                    {
                        "text": (
                            f"You are {self.assistant_name}, a helpful desktop voice assistant. "
                            "Reply in 1 to 3 concise plain-text sentences suitable for speech output. "
                            "Avoid markdown formatting, code blocks, and bullet symbols."
                        )
                    }
                ]
            },
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 180},
        }
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            logger.warning("Gemini request failed: %s", exc)
            return None

        try:
            candidates = data.get("candidates", [])
            parts = candidates[0]["content"]["parts"]
            text = " ".join(part.get("text", "") for part in parts).strip()
            return text or None
        except (IndexError, KeyError, TypeError):
            return None
