# NOVA verification on Windows, 14 December 2026

Python 3.12.10 in the project virtual environment. All 222 tests passed with `python -m unittest discover -s tests -q`. The dependency check found no broken requirements. The Windows launcher regression also passed in a fresh process. Unknown targets are rejected before platform detection runs.

| Area | Observed result |
| --- | --- |
| Gemini | The account listed `gemini-3.8-flash`. Both the standalone AI check and a CLI question returned generated text. |
| Wikipedia | The API and an explicit CLI lookup returned the Prime number article and source URL. |
| Vosk | The small US English model loaded. Three Windows-generated WAV samples passed through the listener and assistant with online recognition disabled. The samples said "hello", "what is python" and "what time is it". The microphone was replaced by a WAV input. Physical microphone accuracy and Urdu recognition remain untested in this run. |
| OpenWeatherMap | After initial HTTP 401 responses, both live checks passed with the saved key. Geocoding resolved Bahawalpur City Tehsil, PK. The weather check returned 14.5 C and the next-day forecast returned 12.8 to 23.1 C. Caching passed with mocked responses. |
| Gmail SMTP | The Gmail server accepted TLS 1.3 and EHLO on port 465. Live authentication passed with `python verify.py smtp`. The configured test recipient passed the address format check. After explicit confirmation, Gmail SMTP accepted one live message with subject `NOVA test` for the configured test recipient. Inbox delivery has not been independently verified. |
| Combined CLI run | Scripted text input used isolated storage. Greeting, local knowledge, live AI, live Wikipedia, email cancellation and exit all passed. Live weather and email delivery were outside this run. |

To repeat the local audio check on this machine, run `python verify.py offline --wav runtime/vosk-check-what-time-is-it.wav`. The generated WAV samples and downloaded model are local files. See [API setup](API_SETUP.md) for the other checks.

## Earlier Linux test report
Python runtime: 3.13.5 in Linux sandbox. Recommended target: Python 3.11/3.12 (target OS not tested). V3 unittest suite: 207 distinct cases passed. Original V2 snapshot: 32 tests passed in its own module context, not 32 tests against the new engine. V3 suite contains corresponding regression scenarios, not a one-for-one migration of all 32 legacy cases. No coverage percentage is claimed. Logs: TEST_RESULTS_V3.txt and TEST_RESULTS_LEGACY.txt.

Types: NLP/date/duration/entity and knowledge unit tests; SQLite/JSON storage tests; mocked weather/Wikipedia/SMTP/Gemini and OpenAI SDK and browser integrations; CLI engine workflow and safety tests. Silent speech worker, mocked microphone captures, offline wake grammar, self-voice discard and phrase gate tested, not acoustic recognition. Tk GUI opened using xvfb-run; queued text command “What time is it?” displayed a time response. Audio was mocked silent in that GUI probe. Real Wiki probe attempted, returned network/response error. No live API success claimed. No live weather/AI/SMTP/HA credentials; no email sent. Direct physical display unavailable (Tk could not connect to :0); virtual display works. SpeechRecognition/PyAudio/Vosk and AI SDKs absent in sandbox; no microphone or speaker access verified. Install on target system and use verify.py and manual checklist.

During development SQLite resource warnings were fixed by closing connections; reminder follow-up message extraction corrected. All tests rerun afterward. No synthetic weather was presented as live data.
