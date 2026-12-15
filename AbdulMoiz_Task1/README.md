# NOVA V3.0 — Advanced AI Voice Assistant

**Oasis Infobyte Internship (OIBSIP) | Abdul Moiz | Task 1**

An educational Python desktop and CLI assistant upgraded from NOVA V2.0. It handles local commands first, then custom responses, local factual answers, configurable AI and Wikipedia. External actions are not executed by AI output. The ZIP contains no real keys, accounts, logs or environment.

## Quick start (Python 3.11 or 3.12 recommended)
In the extracted `AbdulMoiz_Task1` folder:
```
python -m venv .venv
```
Windows PowerShell: `.\.venv\Scripts\Activate.ps1` (or use `.\.venv\Scripts\python.exe` directly). macOS/Linux: `source .venv/bin/activate`.
```
python -m pip install -r requirements.txt
python advanced.py --text --silent
python app.py
python -m unittest discover -s tests -v
```
For microphone/TTS: install `requirements-voice.txt`. For AI: install `requirements-ai.txt`. Copy `.env.example` to `.env` and configure locally. See API_SETUP.md. GUI starts with microphone off. CLI switches to keyboard on microphone/service failure.

## Architecture
```
Mic -> SpeechRecognition -> optional Vosk -> Google fallback
Keyboard -------------------------------> Core Assistant
                                      -> NLTK + routing + entity extraction
                                      -> local actions / JSON / SQLite
                                      -> AI or Wikipedia / weather / SMTP
                                      -> GUI/CLI display -> queued pyttsx3
SQLite scheduler -> alert queue -> speaker / GUI bell
```
`nova/` holds implementation, `data/` holds initial datasets, `runtime/` is created locally. `legacy_v2/` is an unmodified reference snapshot and its original tests; it is NOT the new application. Do not copy legacy files over V3. Start in a new folder; copy credentials individually, never publish `.env`. Custom commands from V2 can be merged into data/custom_commands.json before first launch.

## Features
Beginner: greetings, time/date, Google search, error handling and voice I/O. Advanced: hybrid NLP, 237 local QA entries, 33 custom commands, AI provider abstraction, current weather and tomorrow forecast, confirmed SMTP, persistent reminders, optional local memory, website/app allowlists, Home Assistant adapter and explicitly labeled simulation, GUI and CLI. Integration code is not proof of live success.

## Submission package and verification

This repository includes source code, starter JSON datasets, tests, and documentation. Virtual environments, private `.env` files, runtime logs/databases/audio and downloadable speech models are excluded. For offline speech, download a compatible Vosk model and configure its path as described in INSTALLATION.md.

Clean-package verification (15 December 2026, Linux, Python 3.13.5): all 222 current automated tests passed. A text-only CLI smoke test passed for greeting, local Python knowledge, current time and exit. External services are mocked in automated tests; live APIs, physical audio and the GUI were not retested during packaging. Earlier project reports describe prior test runs separately.

## Documentation
INSTALLATION.md, USER_GUIDE.md, API_SETUP.md, PRIVACY_POLICY.md, TROUBLESHOOTING.md, PROJECT_REPORT.md, REQUIREMENTS_CHECKLIST.md, TEST_REPORT.md, CHANGELOG.md. Review the status matrix before submission: dedicated offline wake recognition needs a compatible Vosk model, hardware and live verification, and several polish items remain incomplete. This is not a production-certified assistant.
