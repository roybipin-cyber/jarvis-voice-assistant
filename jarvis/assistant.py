"""Main assistant loop combining speech I/O, wake-word detection, and commands."""

from __future__ import annotations

import logging
import re

from jarvis.ai_brain import AIBrain
from jarvis.commands import CommandHandler, CommandResult
from jarvis.config import Config, load_config
from jarvis.speech import SpeechEngine

logger = logging.getLogger(__name__)


class JarvisAssistant:
    """High-level orchestrator for the Jarvis voice assistant."""

    def __init__(
        self,
        config: Config | None = None,
        *,
        text_mode: bool = False,
        speech_engine: SpeechEngine | None = None,
        command_handler: CommandHandler | None = None,
    ) -> None:
        self.config = config or load_config()
        self.speech = speech_engine or SpeechEngine(self.config, text_mode=text_mode)
        ai_brain = AIBrain(self.config)
        self.handler = command_handler or CommandHandler(self.config, ai_brain=ai_brain)

    def strip_wake_word(self, text: str) -> str | None:
        """Return command text if wake word is present, otherwise None."""
        wake = re.escape(self.config.wake_word)
        match = re.search(rf"\b{wake}\b[\s,:.-]*(.*)", text, flags=re.IGNORECASE)
        if not match:
            return None
        return match.group(1).strip()

    def process_query(self, query: str) -> CommandResult:
        """Process a single query without running the listen loop."""
        return self.handler.handle(query)

    def run(self, *, use_wake_word: bool = True) -> None:
        """Start the interactive assistant loop."""
        mode_label = "text" if self.speech.text_mode else "voice"
        greeting = (
            f"{self.config.assistant_name} online in {mode_label} mode. "
            "Say 'help' to see what I can do."
        )
        self.speech.speak(greeting)

        try:
            while True:
                raw_input = self.speech.listen()
                if not raw_input:
                    continue

                command = raw_input
                if use_wake_word and not self.speech.text_mode:
                    extracted = self.strip_wake_word(raw_input)
                    if extracted is None:
                        continue
                    command = extracted
                    if not command:
                        self.speech.speak("Yes? How can I help?")
                        continue

                result = self.process_query(command)
                self.speech.speak(result.response)
                if result.should_exit:
                    break
        except KeyboardInterrupt:
            self.speech.speak(f"Shutting down. Have a great day!")
