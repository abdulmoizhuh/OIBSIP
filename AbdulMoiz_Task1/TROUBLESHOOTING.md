# Troubleshooting
- Wrong `You:` transcript: ASR issue. Try headset, quieter room, `python advanced.py --language en-IN` or `--language ur-PK`, `--list-mics`, `--mic 1` (actual index), `--energy 400` (example). Keep quiet during calibration. `--language auto` is experimental. Missing PyAudio/permissions -> text fallback. `python verify.py audio` checks voices and microphone.
- Correct transcript but wrong response: try text mode and report exact phrase. Intent confidence is not calibrated probability; ambiguous requests may fall back to QA. Use explicit actions.
- No voice: install pyttsx3 and OS speech voices. Select compatible installed voice; Urdu availability depends on system. Stop speech may wait for current chunk.
- API missing/401/429: verify .env and provider quota/model activation. Do not expose keys. `python verify.py weather` / `ai` / `wiki`.
- SMTP: app password, port 465, controlled recipient. SMTP acceptance is not inbox delivery.
- GUI fails on headless system: CLI. Linux Tk package may be needed. If GUI remains processing, network retries have bounded timeouts; use text mode for local tasks.
- Invalid custom JSON: back up runtime/custom_commands.json and correct syntax/duplicates; if removed, defaults are restored. Avoid reserved commands.
- Tests: run from project root. `python -m unittest discover -s tests -v`; legacy suite: `cd legacy_v2` then `python -m unittest -v`.
