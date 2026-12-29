# Jarvis Voice Assistant

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A Python desktop voice assistant built with `SpeechRecognition` and `pyttsx3`. It supports wake-word detection, everyday desktop/web commands, system monitoring, persistent notes, an AST-based calculator, and optional Gemini API replies for open-ended questions. There is also a `--text` mode so you can run or test it without a microphone.

## Features

- **Voice & Text Modes:** Uses `SpeechRecognition` and `pyttsx3` for voice I/O, with a `--text` mode for terminal input.
- **Wake-Word Support:** Only listens for commands containing the wake word (e.g. `"Hey Jarvis, what is the time"`). Use `--no-wake-word` to turn this off.
- **Web & Media:** Open sites (`github`, `youtube`, `linkedin`, `gmail`, `stackoverflow`, or any custom domain), search Google, and look up videos on YouTube.
- **Utilities:** Tell time/date, fetch weather from `wttr.in` (no API key needed), read short Wikipedia summaries, and tell programming jokes.
- **Safe Calculator:** Evaluates math expressions using Python's `ast` module instead of `eval()`.
- **System Info:** Check CPU usage, RAM usage, and battery percentage with `psutil`.
- **Notes:** Save, read, and clear timestamped notes in a local text file.
- **Optional Gemini Fallback:** Answers general questions via the Gemini REST API if `GEMINI_API_KEY` is set in `.env`.
- **Unit Tests:** Includes an offline `unittest` suite with GitHub Actions CI.

## Project Structure

```text
jarvis-voice-assistant/
├── jarvis/
│   ├── __init__.py
│   ├── config.py        # Settings and .env loader
│   ├── speech.py        # STT/TTS engine with text fallback
│   ├── ai_brain.py      # Optional Gemini REST client
│   ├── commands.py      # Command routing and safe math parser
│   └── assistant.py     # Main loop and wake-word detection
├── tests/
│   └── test_commands.py
├── .github/workflows/
│   └── ci.yml
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/roybipin-cyber/jarvis-voice-assistant.git
cd jarvis-voice-assistant
```

### 2. Install dependencies

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

On Linux, install PortAudio first if you want microphone support: `sudo apt install portaudio19-dev python3-pyaudio`.

### 3. Configure `.env` (optional)

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS / Linux
```

You can change the assistant name, wake word, speech rate, language (default `en-IN`), or add a `GEMINI_API_KEY` in `.env`.

## Usage

```bash
# Voice mode with wake word ("Jarvis")
python main.py

# Voice mode without wake word
python main.py --no-wake-word

# Keyboard text mode
python main.py --text

# Custom assistant name and wake word
python main.py --name Friday --wake-word friday --text
```

## Example Commands

| Action | Example |
|---|---|
| Greeting | `Hello` / `Good morning` |
| Time & Date | `What is the time?` / `What is today's date?` |
| Open Website | `Open GitHub` / `Open python.org` |
| YouTube | `Play lo-fi beats on YouTube` |
| Google Search | `Search for Python OOP tutorials` |
| Wikipedia | `Who is Ada Lovelace?` |
| Weather | `Weather in Delhi` |
| Calculator | `Calculate 25 * 4` / `What is 12 plus 30?` |
| Notes | `Take a note review DSA notes` / `Read notes` / `Clear notes` |
| System Stats | `System info` / `Battery` / `CPU usage` |
| Joke | `Tell me a joke` |
| Exit | `Goodbye` / `Exit` |

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
