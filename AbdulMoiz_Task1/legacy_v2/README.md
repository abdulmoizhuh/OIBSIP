# NOVA V2 – Refined Python Voice Assistant

**Task 01 | Python Programming | Beginner + Advanced**

## Objective
Build an interactive primarily English-language assistant with support for selected Urdu and Roman Urdu commands that converts microphone audio to text, interprets requests, performs actions and reads responses aloud. The program is a terminal application, not a graphical interface.

## Files
- `beginner.py`: basic microphone, greeting, time/date, web search and error handling; also contains reusable voice input/output.
- `advanced.py`: sentence-pattern intent routing and NLTK-stemmed local QA, weather API, SMTP email, timed reminders, local knowledge and custom commands.
- `custom_commands.json`: editable command-to-response mapping.
- `knowledge_base.json`: editable local question-to-answer mapping.
- `requirements.txt`: Python dependencies.
- `.env.example`: credential template; copy to `.env` locally.
- `.gitignore`: excludes private credentials, virtual environments and caches.
- `test_assistant.py`, `test_refined.py` and `TEST_RESULTS.txt`: automated tests and their recorded results.

## Setup (Python 3.11 or 3.12 recommended)
Open the extracted folder in VS Code, then open Terminal > New Terminal.

Windows PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe beginner.py
```
You can select `.venv` in VS Code using Python: Select Interpreter. If `python` is not recognized, try `py` or install Python from https://www.python.org/downloads/.

macOS: install PortAudio first (`brew install portaudio`, if Homebrew is installed). On Debian/Ubuntu Linux: `sudo apt install portaudio19-dev python3-dev python3-venv espeak-ng libespeak1` (package availability depends on distribution). Then run:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python beginner.py
```
Allow microphone access in your operating system settings. Connect headphones if the assistant hears its own voice. Internet is required for Google speech recognition. pyttsx3 uses the operating system's speech engine.

## Run
The commands below assume your virtual environment is active (or substitute its Python executable as shown above).
```bash
python beginner.py
python advanced.py
```
Use `--text` for keyboard input, or `--text --silent` for a fully text-only demo. For a text-only demo without installing the microphone/TTS dependencies, install just `nltk requests python-dotenv` for the advanced version. The beginner text-only version uses the standard library.

## Updating from V1 on Windows
Stop the running assistant with Ctrl+C. Extract the V2 ZIP. Copy the new project files into your existing project folder and replace matching files. Keep your existing `venv` (or `.venv`) and private `.env` file. Back up custom JSON changes before replacing the supplied examples. From the existing active virtual environment run `python -m pip install -r requirements.txt` and `python advanced.py`.

## Microphone and language troubleshooting
Default recognition uses `en-IN` (South Asian English); actual accuracy depends on your accent, microphone, background noise and the Google recognition service. Keep quiet during the 1.2-second calibration, then speak after `Listening... (speak now)`. The program allows a roughly 1.15-second pause within a sentence and a maximum phrase of 15 seconds. Silence is ignored. Unclear-audio prompts are limited to once per 20 seconds until a successful recognition; repeated misses show a diagnostic tip. A short post-TTS delay and shared microphone/speech lock reduce self-recognition. Headphones are still recommended.

```powershell
python advanced.py --language en-IN
python advanced.py --language en-US
python advanced.py --language ur-PK
python advanced.py --list-mics
python advanced.py --mic 1
python advanced.py --energy 400
python advanced.py --text --silent
```
Select the microphone index shown on your own computer (1 is just an example). The fixed energy threshold is optional: try a higher value if background noise triggers listening, or lower if speech is missed. 400 is an example, not a universal setting. Windows: Settings > System > Sound > Input to check the selected microphone and input level; Settings > Privacy & security > Microphone to enable desktop app microphone access. If the printed `You:` text is wrong, the issue is recognition rather than response routing. `--language ur-PK` may return Urdu script; only selected Urdu commands are supported, and spoken replies remain English. There is no automatic language switching or general Urdu conversation.

## Commands to demonstrate
| Tier | Example | Expected behavior |
|---|---|---|
| Both | Hello | Speak a greeting |
| Both | Hello how are you | Answer the greeting and ask how you are |
| Both | Kya hal hai / کیا حال ہے | Answer the greeting in English |
| Both | How you can help me | Explain available features |
| Both | What is your name? | Introduce NOVA |
| Both | Thank you | Respond politely |
| Beginner | What is the time? | Local system time |
| Beginner | What is the date today? | Local system date |
| Beginner | Search for Python programming | Open Google search |
| Beginner | Unknown command | Ask for repetition |
| Both | Exit | End the program |
| Advanced | Could you let me know the current time please? | Recognize time intent |
| Advanced | How is the weather in Lahore? | Fetch current conditions if API configured |
| Advanced | Remind me to study in five seconds | Timed audible alert while program is open |
| Advanced | Send an email | Ask subject, body and confirmation |
| Advanced | Who invented Python? | Answer from local knowledge base |
| Advanced | Motivate me | Use configured custom response |

## Weather setup
Register your own account at https://home.openweathermap.org/users/sign_up and create an API key at https://home.openweathermap.org/api_keys. Confirm the account has free access to the Geocoding and Current Weather APIs; no paid subscription is required for the intended setup. Do not share your key. Copy `.env.example` to `.env` and enter `OPENWEATHER_API_KEY=your_key_here`. Restart the program. A new key may take time to activate. The program uses geocoding to resolve the city, then current weather data in Celsius; where cities share a name, use an unambiguous city name; for ambiguous cities, the first matching location is returned. It reports the first matching location. It reports current conditions, not future forecasts.

## Test email setup
Use a dedicated test/dummy sender and a recipient inbox you control. For Gmail, enable two-step verification and generate an app password if the account allows it (https://support.google.com/accounts/answer/185833). Do not enter your usual account password. Configure `.env`:
```ini
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_EMAIL=your-test-address@example.com
SMTP_PASSWORD=your-test-app-password
TEST_RECIPIENT=your-controlled-inbox@example.com
```
Replace the placeholders with your test credentials locally. Other providers may use different settings; this example uses implicit TLS on port 465. Say `Send an email`, then give the subject and message, and say `Confirm send` only after checking the preview. Anything else cancels. Never commit or submit `.env`.

## How the advanced version works
The revised intent system uses normalized sentences, anchored grammatical patterns and extraction of search topics, cities and durations. This is intentionally conservative: the earlier small Naive Bayes model often classified partial or unfamiliar phrases as greetings. NLTK tokenization and stemming normalize known QA questions without guessing an unrelated answer. Unknown factual questions offer a Google search, which requires a yes response; NOVA does not read live Google answers. This is a hybrid rules/NLP assistant, not a large language model. Add custom responses by editing `custom_commands.json`, e.g. `"study tip": "Practice Python daily."` inside the JSON object, separating entries with commas. Config files are read for each command. Reminders use `threading.Timer`; a single speech worker serializes TTS messages. Reminders are not persistent and are cancelled on exit. The microphone and speaker share a lock, so a reminder may wait for the current listening window to finish before speaking. Durations support numeric values or common English number words from one second to 24 hours.

## Privacy and data handling
- Microphone audio is sent to Google's speech recognition service when voice mode is used; internet is needed. The program does not explicitly save raw recordings. Third-party service processing/retention is subject to its own policies. Do not dictate sensitive data.
- Recognized commands and responses appear in the terminal, including email subject/body previews. No command history file is written by this program. Terminal scrollback can retain displayed text.
- `pyttsx3` speaks locally through the operating system. Time/date, intent classification, local QA and timers are processed locally.
- Search terms are sent to Google when a browser search is opened. Weather city names, coordinates and the API key are sent to OpenWeather over HTTPS. Confirmed test email content and SMTP credentials are transmitted to the configured email service over TLS; messages may be retained by sender and recipient providers.
- Credentials are stored in local `.env` in plain text (not encrypted), excluded by `.gitignore`; restrict file access and never submit that file. Configuration and local knowledge are stored as JSON. Use `--text --silent` to avoid microphone and TTS; external actions still use the internet.

## Testing and limitations
Run `python -m unittest -v`. The suite includes 32 automated tests, including transcript regressions, intent routing, simulated microphone timeouts and unclear audio, timer alerts, browser URLs, local QA and mocked weather/SMTP. Both programs were also run in text-only mode. See `TEST_RESULTS.txt` for the ten repeated runs. Actual microphone recognition and audible speech on your Windows device, live weather/email and browser behavior still require local testing. The tests do not measure real voice recognition accuracy. No external account or API key has been created. General knowledge is limited to the supplied local database; arbitrary questions are not answered by an AI model. No smart-home integration is included because it is not in the feature checklist.

## Learning references
- SpeechRecognition setup: https://pypi.org/project/SpeechRecognition/
- pyttsx3 setup: https://pypi.org/project/pyttsx3/
- Beginner video: https://www.youtube.com/watch?v=yLb3Uk_lFgo
- NLTK chatbot tutorial (uses a different ML model): https://www.youtube.com/watch?v=t933Gh5fNrc
- Weather tutorial: https://www.youtube.com/watch?v=uWyKu7ulGJw
- Weather API docs: https://openweathermap.org/api/current
- NLTK documentation: https://www.nltk.org/
