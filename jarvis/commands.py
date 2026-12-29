"""Modular command routing and action handlers for Jarvis."""

from __future__ import annotations

import ast
import datetime as dt
import operator
import random
import re
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from jarvis.ai_brain import AIBrain
from jarvis.config import Config

SITE_MAP: dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "linkedin": "https://www.linkedin.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "gmail": "https://mail.google.com",
    "instagram": "https://www.instagram.com",
    "chatgpt": "https://chatgpt.com",
    "reddit": "https://www.reddit.com",
}

TECH_JOKES: tuple[str, ...] = (
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "A SQL query walks into a bar, sees two tables, and asks: may I join you?",
    "There are only 10 kinds of people in the world: those who understand binary and those who don't.",
    "Why did the developer go broke? Because they used up all their cache.",
    "Debugging is like being a detective in a crime movie where you are also the murderer.",
)

EXIT_KEYWORDS: tuple[str, ...] = ("exit", "quit", "goodbye", "good bye", "bye", "stop listening", "shut down")

_ALLOWED_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_ALLOWED_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str) -> int | float:
    """Safely evaluate basic arithmetic expressions using Python's AST."""
    cleaned = expression.strip().lower()
    replacements = {
        "plus": "+",
        "minus": "-",
        "multiplied by": "*",
        "multiply by": "*",
        "times": "*",
        "divided by": "/",
        "divide by": "/",
        "x": "*",
        "×": "*",
        "÷": "/",
        "^": "**",
    }
    for word, symbol in replacements.items():
        if word.isalpha() or " " in word:
            cleaned = re.sub(rf"\b{re.escape(word)}\b", symbol, cleaned)
        else:
            cleaned = cleaned.replace(word, symbol)

    cleaned = re.sub(r"[^0-9+\-*/().%\s]", "", cleaned).strip()
    if not cleaned:
        raise ValueError("No valid math expression found.")

    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Invalid math expression.") from exc

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY_OPS:
            return _ALLOWED_UNARY_OPS[type(node.op)](_eval(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BIN_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent is too large.")
            return _ALLOWED_BIN_OPS[type(node.op)](left, right)
        raise ValueError("Unsupported arithmetic operation.")

    result = _eval(tree)
    return int(result) if result.is_integer() else round(result, 4)


@dataclass(frozen=True)
class CommandResult:
    """Structured outcome returned by CommandHandler.handle."""

    response: str
    should_exit: bool = False


def _default_wikipedia_lookup(topic: str) -> str:
    try:
        import wikipedia  # type: ignore
    except ImportError:
        return "Wikipedia package is not installed. Run pip install wikipedia to enable it."

    try:
        wikipedia.set_lang("en")
        return wikipedia.summary(topic, sentences=2, auto_suggest=True)
    except wikipedia.DisambiguationError as exc:
        options = ", ".join(exc.options[:3])
        return f"There are multiple results for {topic}. Did you mean {options}?"
    except wikipedia.PageError:
        return f"Sorry, I could not find a Wikipedia page for {topic}."
    except Exception:
        return f"I ran into an issue while looking up {topic} on Wikipedia."


def _default_weather_lookup(city: str = "") -> str:
    encoded_city = urllib.parse.quote(city.strip())
    url = f"https://wttr.in/{encoded_city}?format=3"
    request = urllib.request.Request(url, headers={"User-Agent": "JarvisVoiceAssistant/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=6) as response:
            text = response.read().decode("utf-8").strip()
            return text or "I could not read the weather right now."
    except (urllib.error.URLError, TimeoutError):
        return "I could not reach the weather service. Please check your internet connection."


class CommandHandler:
    """Matches natural-language commands to assistant actions."""

    def __init__(
        self,
        config: Config,
        *,
        ai_brain: AIBrain | None = None,
        open_url: Callable[[str], object] = webbrowser.open,
        now_fn: Callable[[], dt.datetime] = dt.datetime.now,
        wikipedia_fn: Callable[[str], str] = _default_wikipedia_lookup,
        weather_fn: Callable[[str], str] = _default_weather_lookup,
    ) -> None:
        self.config = config
        self.ai_brain = ai_brain
        self.open_url = open_url
        self.now_fn = now_fn
        self.wikipedia_fn = wikipedia_fn
        self.weather_fn = weather_fn
        self.notes_file: Path = config.notes_file

    def handle(self, raw_query: str) -> CommandResult:
        """Route a user command and return the spoken response."""
        query = raw_query.strip()
        lowered = query.lower()

        if not lowered:
            return CommandResult("I didn't catch that. Please try again.")

        if self._matches_exit(lowered):
            return CommandResult(f"Goodbye! {self.config.assistant_name} going offline.", should_exit=True)

        if any(phrase in lowered for phrase in ("who are you", "your name", "introduce yourself")):
            return CommandResult(
                f"I am {self.config.assistant_name}, your Python voice assistant. "
                "I can open websites, search the web, fetch Wikipedia summaries, check the weather, "
                "run calculations, monitor system stats, and take notes."
            )

        if lowered in ("help", "what can you do", "commands"):
            return CommandResult(
                "You can ask me for the time, date, weather, system info, jokes, math calculations, "
                "Wikipedia summaries, notes, YouTube searches, or to open popular websites."
            )

        if re.search(r"\b(hello|hi|hey|good morning|good afternoon|good evening)\b", lowered):
            return CommandResult(self._greeting_reply())

        if re.search(r"\b(time|current time)\b", lowered) and "weather" not in lowered:
            now = self.now_fn()
            return CommandResult(f"It is {now.strftime('%I:%M %p')}.")

        if re.search(r"\b(date|today's date|what day is it)\b", lowered):
            now = self.now_fn()
            return CommandResult(f"Today is {now.strftime('%A, %B %d, %Y')}.")

        if lowered.startswith("open "):
            return CommandResult(self._handle_open(lowered.removeprefix("open ").strip()))

        if "on youtube" in lowered or lowered.startswith("play "):
            return CommandResult(self._handle_youtube(lowered))

        if lowered.startswith("search for ") or lowered.startswith("google "):
            term = re.sub(r"^(search for|google)\s+", "", query, flags=re.IGNORECASE).strip()
            return CommandResult(self._handle_google_search(term))

        if lowered.startswith(("take a note", "remember ", "note that ")):
            return CommandResult(self._handle_add_note(query))

        if any(phrase in lowered for phrase in ("read notes", "show notes", "my notes", "read my notes")):
            return CommandResult(self._handle_read_notes())

        if "clear notes" in lowered or "delete notes" in lowered:
            return CommandResult(self._handle_clear_notes())

        if any(word in lowered for word in ("system info", "battery", "cpu", "ram", "memory usage")):
            return CommandResult(self._handle_system_info())

        if "weather" in lowered:
            return CommandResult(self._handle_weather(lowered))

        if "joke" in lowered or "make me laugh" in lowered:
            return CommandResult(random.choice(TECH_JOKES))

        if lowered.startswith(("calculate ", "compute ", "solve ")):
            expr = re.sub(r"^(calculate|compute|solve)\s+", "", query, flags=re.IGNORECASE).strip()
            return CommandResult(self._handle_calculate(expr))

        if lowered.startswith("what is ") and re.search(r"\d", lowered):
            expr = re.sub(r"^what is\s+", "", query, flags=re.IGNORECASE).strip(" ?")
            return CommandResult(self._handle_calculate(expr))

        if lowered.startswith(("wikipedia ", "who is ", "tell me about ", "what is ")):
            topic = re.sub(
                r"^(wikipedia|who is|tell me about|what is)\s+", "", query, flags=re.IGNORECASE
            ).strip(" ?")
            if topic:
                return CommandResult(self.wikipedia_fn(topic))

        if self.ai_brain and self.ai_brain.is_configured:
            ai_reply = self.ai_brain.ask(query)
            if ai_reply:
                return CommandResult(ai_reply)

        return CommandResult(
            "I am not sure how to handle that yet. Try saying 'help', or configure GEMINI_API_KEY "
            "in your .env file for AI-powered answers."
        )

    def _matches_exit(self, lowered: str) -> bool:
        return any(lowered == keyword or lowered.startswith(f"{keyword} ") for keyword in EXIT_KEYWORDS)

    def _greeting_reply(self) -> str:
        hour = self.now_fn().hour
        if hour < 12:
            period = "Good morning"
        elif hour < 17:
            period = "Good afternoon"
        else:
            period = "Good evening"
        return f"{period}! I am {self.config.assistant_name}. How can I help you?"

    def _handle_open(self, target: str) -> str:
        target = target.strip(" .")
        if not target:
            return "Please tell me which website to open."

        if target in SITE_MAP:
            self.open_url(SITE_MAP[target])
            return f"Opening {target}."

        if "." in target and " " not in target:
            url = target if target.startswith(("http://", "https://")) else f"https://{target}"
            self.open_url(url)
            return f"Opening {target}."

        encoded = urllib.parse.quote_plus(target)
        self.open_url(f"https://www.google.com/search?q={encoded}")
        return f"I couldn't find a shortcut for {target}, so I searched Google for it."

    def _handle_youtube(self, lowered: str) -> str:
        query = re.sub(r"^play\s+", "", lowered)
        query = re.sub(r"\s*on youtube$", "", query).strip()
        if not query:
            self.open_url(SITE_MAP["youtube"])
            return "Opening YouTube."
        encoded = urllib.parse.quote_plus(query)
        self.open_url(f"https://www.youtube.com/results?search_query={encoded}")
        return f"Searching YouTube for {query}."

    def _handle_google_search(self, term: str) -> str:
        if not term:
            return "What would you like me to search for?"
        encoded = urllib.parse.quote_plus(term)
        self.open_url(f"https://www.google.com/search?q={encoded}")
        return f"Searching Google for {term}."

    def _handle_add_note(self, raw_query: str) -> str:
        note = re.sub(r"^(take a note( that)?|remember( that)?|note that)\s*:?\s*", "", raw_query, flags=re.IGNORECASE).strip()
        if not note:
            return "What would you like me to note down?"
        timestamp = self.now_fn().strftime("%Y-%m-%d %H:%M")
        self.notes_file.parent.mkdir(parents=True, exist_ok=True)
        with self.notes_file.open("a", encoding="utf-8") as handle:
            handle.write(f"[{timestamp}] {note}\n")
        return f"Saved note: {note}"

    def _handle_read_notes(self) -> str:
        if not self.notes_file.exists():
            return "You don't have any saved notes yet."
        lines = [line.strip() for line in self.notes_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not lines:
            return "You don't have any saved notes yet."
        recent = lines[-5:]
        return "Here are your recent notes: " + " | ".join(recent)

    def _handle_clear_notes(self) -> str:
        if self.notes_file.exists():
            self.notes_file.write_text("", encoding="utf-8")
        return "All notes have been cleared."

    def _handle_system_info(self) -> str:
        try:
            import psutil  # type: ignore
        except ImportError:
            return "psutil is not installed. Run pip install psutil to check system stats."

        cpu = psutil.cpu_percent(interval=0.2)
        memory = psutil.virtual_memory().percent
        parts = [f"CPU usage is {cpu:.0f} percent", f"RAM usage is {memory:.0f} percent"]
        battery = psutil.sensors_battery()
        if battery is not None:
            status = "charging" if battery.power_plugged else "on battery"
            parts.append(f"battery is at {battery.percent:.0f} percent and {status}")
        return "System status: " + ", ".join(parts) + "."

    def _handle_weather(self, lowered: str) -> str:
        match = re.search(r"weather\s+(?:in|for|at)\s+([a-zA-Z\s]+)", lowered)
        city = match.group(1).strip() if match else ""
        return self.weather_fn(city)

    def _handle_calculate(self, expression: str) -> str:
        try:
            result = safe_calculate(expression)
        except ZeroDivisionError:
            return "I cannot divide by zero."
        except Exception:
            return f"I couldn't evaluate '{expression}'. Try something like 'calculate 25 * 4'."
        return f"The answer is {result}."
