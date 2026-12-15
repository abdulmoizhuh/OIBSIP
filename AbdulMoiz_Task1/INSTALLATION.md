# Installation
Use Python 3.11/3.12 and an ordinary user account. No system-level changes are automatic. Windows: run `powershell -ExecutionPolicy Bypass -File install.ps1` only after reviewing the local script, or use the manual README commands. Linux/macOS: `sh install.sh`. Both scripts install core dependencies and copy a blank environment template if needed. For existing V2, use a new folder and virtual environment.

Optional voice stack: `python -m pip install -r requirements-voice.txt`. Windows: use supported PyAudio wheels; if unavailable, use Python 3.11/3.12. Ubuntu/Debian: distribution packages `python3-tk`, `portaudio19-dev`, `python3-dev`, and `espeak-ng` may be necessary; install only after reviewing with your package manager. macOS: Python.org Python includes Tk; install PortAudio through your trusted package manager if a wheel is unavailable. Enable microphone permission for your terminal/IDE in system privacy settings. Check `python advanced.py --list-mics`.

Optional AI stack: `python -m pip install -r requirements-ai.txt`. If optional installation fails, core text mode remains usable. Dependencies are version ranges, not a fully locked cross-platform environment. GUI needs a desktop display; use CLI on headless systems.

Vosk: download a compatible model for the desired language from https://alphacephei.com/vosk/models and extract locally. Set VOSK_MODEL to the extracted directory; set SPEECH_ONLINE=false to prohibit Google fallback. No model is bundled. A suitable Urdu model must be sourced separately if available; English models do not recognize Urdu reliably.

Run `python app.py`, `python advanced.py`, or `python beginner.py`. Use `--text --silent` for text-only testing. On Windows if activation is blocked, use `.venv\Scripts\python.exe app.py` instead. On Linux/macOS use `.venv/bin/python app.py`.
