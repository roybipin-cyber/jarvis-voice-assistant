"""CLI entry point for Jarvis Voice Assistant."""

from __future__ import annotations

import argparse
import logging

from jarvis.assistant import JarvisAssistant
from jarvis.config import load_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jarvis",
        description="Jarvis - Modular Python Voice Assistant with optional Gemini AI fallback.",
    )
    parser.add_argument(
        "--text",
        action="store_true",
        help="Run in keyboard text mode (no microphone or speakers required).",
    )
    parser.add_argument(
        "--no-wake-word",
        action="store_true",
        help="Process every spoken phrase immediately without requiring the wake word.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Custom assistant name (defaults to ASSISTANT_NAME env var or 'Jarvis').",
    )
    parser.add_argument(
        "--wake-word",
        type=str,
        default=None,
        help="Custom wake word for voice mode (defaults to WAKE_WORD env var or assistant name).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable verbose debug logging.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    config = load_config(assistant_name=args.name, wake_word=args.wake_word)
    assistant = JarvisAssistant(config=config, text_mode=args.text)
    assistant.run(use_wake_word=not args.no_wake_word)


if __name__ == "__main__":
    main()
