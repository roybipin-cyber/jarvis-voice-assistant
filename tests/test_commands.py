"""Unit tests for Jarvis command routing, wake-word handling, and safe math."""

from __future__ import annotations

import datetime as dt
import tempfile
import unittest
from pathlib import Path

from jarvis.assistant import JarvisAssistant
from jarvis.commands import CommandHandler, safe_calculate
from jarvis.config import Config


class _StubAIBrain:
    is_configured = True

    def __init__(self, reply: str | None) -> None:
        self._reply = reply
        self.last_prompt: str | None = None

    def ask(self, prompt: str) -> str | None:
        self.last_prompt = prompt
        return self._reply


class TestSafeCalculate(unittest.TestCase):
    def test_basic_operations(self) -> None:
        self.assertEqual(safe_calculate("12 + 8"), 20)
        self.assertEqual(safe_calculate("25 * 4"), 100)
        self.assertEqual(safe_calculate("10 divided by 4"), 2.5)
        self.assertEqual(safe_calculate("2 ^ 5"), 32)
        self.assertEqual(safe_calculate("5 times 6 minus 3"), 27)

    def test_rejects_unsafe_code(self) -> None:
        with self.assertRaises(ValueError):
            safe_calculate("__import__('os').system('echo hi')")


class TestCommandHandler(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.notes_path = Path(self.temp_dir.name) / "notes.txt"
        self.opened_urls: list[str] = []
        self.config = Config(notes_file=self.notes_path)
        self.fixed_now = dt.datetime(2026, 12, 29, 9, 30, 0)
        self.handler = CommandHandler(
            self.config,
            open_url=lambda url: self.opened_urls.append(url),
            now_fn=lambda: self.fixed_now,
            wikipedia_fn=lambda topic: f"Summary for {topic}.",
            weather_fn=lambda city: f"Sunny in {city or 'local area'}.",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_greeting_time_and_date(self) -> None:
        self.assertIn("Good morning", self.handler.handle("hello").response)
        self.assertEqual(self.handler.handle("what is the time").response, "It is 09:30 AM.")
        self.assertIn("December 29, 2026", self.handler.handle("what is today's date").response)

    def test_open_site_and_custom_domain(self) -> None:
        res = self.handler.handle("open github")
        self.assertEqual(res.response, "Opening github.")
        self.assertEqual(self.opened_urls[-1], "https://github.com")

        self.handler.handle("open python.org")
        self.assertEqual(self.opened_urls[-1], "https://python.org")

    def test_youtube_and_google_search(self) -> None:
        self.handler.handle("play lo-fi beats on youtube")
        self.assertIn("youtube.com/results?search_query=lo-fi+beats", self.opened_urls[-1])

        self.handler.handle("search for Python tutorials")
        self.assertIn("google.com/search?q=Python+tutorials", self.opened_urls[-1])

    def test_notes_lifecycle(self) -> None:
        self.assertIn("don't have any saved notes", self.handler.handle("read notes").response)
        self.assertIn("Saved note", self.handler.handle("take a note review DSA notes").response)
        self.assertIn("review DSA notes", self.handler.handle("read notes").response)
        self.assertIn("cleared", self.handler.handle("clear notes").response)
        self.assertIn("don't have any saved notes", self.handler.handle("show notes").response)

    def test_calculate_and_division_by_zero(self) -> None:
        self.assertEqual(self.handler.handle("calculate 15 * 3").response, "The answer is 45.")
        self.assertEqual(self.handler.handle("what is 12 + 30").response, "The answer is 42.")
        self.assertEqual(self.handler.handle("calculate 10 / 0").response, "I cannot divide by zero.")

    def test_wikipedia_and_weather(self) -> None:
        self.assertEqual(self.handler.handle("who is Ada Lovelace").response, "Summary for Ada Lovelace.")
        self.assertEqual(self.handler.handle("weather in Delhi").response, "Sunny in delhi.")

    def test_exit_command(self) -> None:
        result = self.handler.handle("goodbye")
        self.assertTrue(result.should_exit)

    def test_ai_fallback(self) -> None:
        brain = _StubAIBrain("Python was created by Guido van Rossum.")
        handler = CommandHandler(self.config, ai_brain=brain)  # type: ignore[arg-type]
        result = handler.handle("tell me an interesting fact about Python history")
        self.assertEqual(result.response, "Python was created by Guido van Rossum.")
        self.assertIsNotNone(brain.last_prompt)


class TestWakeWord(unittest.TestCase):
    def test_strip_wake_word(self) -> None:
        assistant = JarvisAssistant(config=Config(wake_word="jarvis"), text_mode=True)
        self.assertEqual(assistant.strip_wake_word("Hey Jarvis, what is the time"), "what is the time")
        self.assertEqual(assistant.strip_wake_word("jarvis"), "")
        self.assertIsNone(assistant.strip_wake_word("what is the time"))


if __name__ == "__main__":
    unittest.main()
