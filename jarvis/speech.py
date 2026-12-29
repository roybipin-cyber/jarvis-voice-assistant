"""Speech-to-text and text-to-speech engine with graceful text fallback."""

from __future__ import annotations

import logging

from jarvis.config import Config

logger = logging.getLogger(__name__)


class SpeechEngine:
    """Handles audio output (TTS) and input (STT) with console fallback."""

    def __init__(self, config: Config, *, text_mode: bool = False) -> None:
        self.config = config
        self.text_mode = text_mode
        self._tts_engine = None
        self._recognizer = None

        if not self.text_mode:
            self._init_tts()
            self._init_stt()

    def _init_tts(self) -> None:
        try:
            import pyttsx3  # type: ignore

            engine = pyttsx3.init()
            engine.setProperty("rate", self.config.speech_rate)
            engine.setProperty("volume", self.config.volume)
            self._select_voice(engine)
            self._tts_engine = engine
        except Exception as exc:  # pragma: no cover - hardware/driver dependent
            logger.warning("TTS unavailable (%s). Falling back to text output.", exc)
            self._tts_engine = None

    def _select_voice(self, engine: object) -> None:
        try:
            voices = engine.getProperty("voices")  # type: ignore[attr-defined]
            if not voices:
                return
            gender = self.config.voice_gender
            preferred_tokens = ("female", "zira", "samantha") if gender == "female" else ("male", "david", "mark", "alex")
            for voice in voices:
                descriptor = f"{getattr(voice, 'name', '')} {getattr(voice, 'id', '')}".lower()
                if any(token in descriptor for token in preferred_tokens):
                    engine.setProperty("voice", voice.id)  # type: ignore[attr-defined]
                    return
        except Exception:  # pragma: no cover - driver dependent
            return

    def _init_stt(self) -> None:
        try:
            import speech_recognition as sr  # type: ignore

            recognizer = sr.Recognizer()
            recognizer.pause_threshold = 0.8
            recognizer.dynamic_energy_threshold = True
            self._recognizer = recognizer
        except ImportError:  # pragma: no cover - optional in test environments
            logger.warning("SpeechRecognition not installed. Switching to text mode.")
            self.text_mode = True
            self._recognizer = None

    def speak(self, text: str) -> None:
        """Print text and speak it aloud when TTS is enabled."""
        print(f"{self.config.assistant_name}: {text}")
        if self.text_mode or self._tts_engine is None:
            return
        try:
            self._tts_engine.say(text)
            self._tts_engine.runAndWait()
        except Exception as exc:  # pragma: no cover - audio device dependent
            logger.warning("Speech synthesis failed: %s", exc)

    def listen(self) -> str | None:
        """Capture a command from microphone or stdin when in text mode."""
        if self.text_mode or self._recognizer is None:
            try:
                user_input = input("You: ").strip()
                return user_input or None
            except EOFError:
                return "exit"

        import speech_recognition as sr  # type: ignore

        try:
            with sr.Microphone() as source:
                print("\nListening...")
                self._recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self._recognizer.listen(
                    source,
                    timeout=self.config.listen_timeout,
                    phrase_time_limit=self.config.phrase_time_limit,
                )
        except sr.WaitTimeoutError:
            return None
        except OSError as exc:
            logger.error("Microphone error (%s). Switching to text mode.", exc)
            self.text_mode = True
            return None

        try:
            transcript = self._recognizer.recognize_google(audio, language=self.config.language)
            print(f"You: {transcript}")
            return transcript.strip()
        except sr.UnknownValueError:
            return None
        except sr.RequestError as exc:
            logger.warning("Speech recognition service error: %s", exc)
            return None
