# Configure real services locally
Copy `.env.example` to `.env`. Do not send secrets to anyone. Restart NOVA after edits. Run `python verify.py status` to check local settings. AI needs a supported provider, its key and a model. Use the live checks below to verify access.

## Local verification

Run these commands from the project folder with the virtual environment active. Save credentials only in your own `.env`. Restart NOVA after changing settings.

| Command | What it does |
| --- | --- |
| `python verify.py ai` | Sends a short Python question to the selected model. API usage may be billed. |
| `python verify.py wiki` | Looks up a prime number on Wikipedia. In NOVA, say `Wikipedia prime number` to bypass AI. |
| `python verify.py weather` | Fetches current conditions for `DEFAULT_CITY`. |
| `python verify.py forecast` | Fetches tomorrow's forecast for the same city. |
| `python verify.py smtp` | Logs in over TLS and disconnects without sending email. |
| `python verify.py email` | Displays the recipient and requires `SEND TEST` before sending one message. |
| `python verify.py offline --wav sample.wav` | Transcribes up to 12 seconds of a local PCM WAV file with Vosk. No microphone, online fallback or command execution. |

## Offline speech

Install the voice requirements and extract a [Vosk model](https://alphacephei.com/vosk/models) under `models/`. For English, one option is `VOSK_MODEL=models/vosk-model-small-en-us-0.15`. Relative paths start at the NOVA project folder. Set `SPEECH_ONLINE=false` for offline-only speech recognition. With online fallback enabled, NOVA may send audio to Google if local recognition fails. AI and Wikipedia queries use separate network connections.

## Weather
1. Create your own account at https://home.openweathermap.org/users/sign_up and confirm email.
2. Visit https://home.openweathermap.org/api_keys and create/copy a key. Confirm Current Weather, Geocoding and 5-day/3-hour forecast entitlement. Wait for provider activation if a newly created key returns 401; no exact activation time is guaranteed.
3. Set `OPENWEATHER_API_KEY=...` and `DEFAULT_CITY=Bahawalpur,PK`.
4. Run `python verify.py weather`. Expected: real city, temperature, feels-like, humidity, pressure and wind. Run `forecast tomorrow in Islamabad` through NOVA for forecast. No paid API plan is assumed. Forecast is based on tomorrow's available 3-hour samples; rain probability is the maximum precipitation probability, not a guarantee. Min/max current conditions are local values, not daily extremes.

## AI (choose one provider)
Gemini: create a key in https://aistudio.google.com/apikey, review quota/billing and model availability. Set `AI_PROVIDER=gemini`, `GEMINI_API_KEY=...`, `AI_MODEL=` to an available text model identifier listed in your account. OpenAI: https://platform.openai.com/api-keys, set `AI_PROVIDER=openai`, `OPENAI_API_KEY=...`, and an available Responses-compatible model. ChatGPT subscription does not supply API credits. Install AI requirements. Run `python verify.py ai`. Expected: AI-generated explanation of a for loop. No default model is hardcoded because access/model lifecycles vary. Errors are explicit; local knowledge remains available. Requests may incur fees. SDK references: https://googleapis.github.io/python-genai/ and https://developers.openai.com/api/reference/python .

## Wikipedia
No key. Run `python verify.py wiki`. Expected: article excerpt with source URL. This is article retrieval, not guaranteed exact question answering; ambiguous pages are skipped. Official docs https://www.mediawiki.org/wiki/API:Search_and_discovery .

## Email (controlled dummy account only)
Create a separate test Google account at https://accounts.google.com/signup. Enable 2-Step Verification in Google account Security, then create an App Password if eligible (https://support.google.com/accounts/answer/185833). If unavailable, use a test provider offering SMTP over implicit TLS. Set SMTP_HOST=smtp.gmail.com, SMTP_PORT=465, SMTP_EMAIL=your test address, SMTP_PASSWORD=your generated app password, TEST_RECIPIENT=an inbox you own or have permission to use. Use `data/contacts.json` or `runtime/contacts.json` with aliases such as `{"test friend":"controlled@example.com"}` (replace example). Run `python verify.py email` and type SEND TEST only if recipient is correct. Expected SMTP acceptance; independently open inbox to confirm delivery. CLI: send email, recipient, subject, body, edit or confirm send. No sending without exact confirmation. Never use normal account password.

## Home Assistant (optional)
Set HA_URL to HTTPS endpoint, HA_TOKEN to a long-lived token created in your HA profile, HA_ALLOWED_ENTITIES to comma-separated exact light/switch identifiers. `smart home devices` lists state; `turn on light.desk` asks for confirmation. `simulated devices` and `simulate turn on light.desk` use clearly labeled in-memory simulation only. See https://developers.home-assistant.io/docs/api/rest/ . Physical device checks are pending. Use a restricted account, not admin credentials where feasible.
