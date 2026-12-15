# Requirements verification — V2 to V3
Status abbreviations: CV = COMPLETE AND VERIFIED (scope is listed test only); EC = IMPLEMENTED — EXTERNAL CONFIGURATION REQUIRED; PT = IMPLEMENTED — PRACTICAL TESTING PENDING; PI = PARTIALLY IMPLEMENTED; B = BLOCKED; NI = NOT IMPLEMENTED. Passing mocks is not live verification.

| Requirement / audit finding | V2 | V3 status | Source | Evidence / remaining work |
|---|---|---|---|---|
| Microphone and online speech | Present, weak | PT | speech.py | physical audio unavailable; setup and verify audio |
| Greetings and conversation | Limited | CV (text) | nlp/core | transcript and intent tests |
| Time/date and varied phrases | Rigid | CV (text) | nlp/core | tests for exact audit phrases, timezone |
| Google search | Present | PT | actions | URL mocked; real browser pending |
| Graceful recognition errors | Present | PT | speech | online transcript, timeout, disconnected mic and self-voice discard mocked; hardware not tested |
| Continuous pyttsx3 | Present | PT | speech | queue/silent worker tested; audible output pending |
| NLP/NLTK intent, stemming, fuzzy, confidence | Mostly regex | PI | nlp, data/intents | 76 training phrases; held-out phrases tested, limited semantics and confidence not calibrated |
| Urdu/Roman Urdu/mixed/auto | Limited | PI | speech/nlp/AI | selected commands, heuristic auto, Urdu TTS installed voices only; mixed audio not verified |
| Offline voice | Missing | EC | speech | Vosk adapter; model and hardware required |
| AI general conversation, educational/code/math | Missing | EC | services.AI | OpenAI and Gemini adapters mocked; real SDK calls pending; choose model/key |
| Dynamic general knowledge | 14 entries | CV (local); EC (external) | data/services/core | 237 entries, Python follow-up; Wiki mocked, real probe failed |
| Weather API, country comma, forecast, units/cache | Key absent, comma lost | EC | services/nlp | mock success, missing/invalid city and forecast/cache tests; actual key needed |
| Email and voice recipient, preview/edit/cancel | fixed recipient | EC | services/core | SMTP and workflow mocks; real controlled credentials/inbox needed |
| Combined durations 5400/90/8130 | wrong | CV | nlp | distinct duration tests |
| Persistent reminders and missed alert | missing | CV (storage); PT (audio) | storage/core | restore, recurrence, missed, list/cancel/edit tests; audible pending |
| Exact dates/recurrence/timezone/snooze | missing | PI | storage/core | fixed interval recurrence, limited date grammar; wall-clock DST and message edit UI limited |
| Closed-app reminder service | missing | NI | — | requires OS-specific task setup, app must run |
| Custom conflicts good night/introduce yourself | broken | CV | storage/core/data | priority, override, persistence and voice-text tests; 33 entries |
| Custom actions/conflict detection | limited | PI | storage/core | text-only responses, normalized duplicate/reserved checks; not full semantic conflicts or arbitrary actions |
| Memory and follow-up | missing | PI | storage/core | bounded, optional persistence and clear tested; local context limited to Python, AI richer when configured; preference persistence incomplete |
| Wake word | missing | PI | speech | optional constrained Vosk wake grammar and online phrase gate; mock tested; no physical false activation evaluation |
| GUI/dashboard/theme | missing | PT | gui | virtual display transcript test; actual desktop/audio pending |
| GUI feature polish | missing | PI | gui | status, tabs, controls; no animated waveform, inline AI provider picker, dedicated email form, live connectivity icon, or persistent GUI preferences |
| Website/application launch | missing | PT | actions | allowlist and injection rejection test; actual installed apps/platforms pending |
| Smart home | missing | EC | services/core | simulation tested; HTTPS adapter requires token/physical device |
| Activity, logging, diagnostics | missing | PI | config/gui/verify | rotating redacted metadata, status, display; clear logs on disk manually; no full health monitoring |
| Privacy/security/.env | basic | CV (documentation and tested gates) | config/services/PRIVACY_POLICY | no credentials bundled; plaintext local data, no universal secret detector |
| Actual API registration/activation | missing | B | API_SETUP | user must create own accounts; no credentials supplied |
| Physical mic/TTS/browser/email delivery | unverified | B | verify | no physical devices/credentials; manual verification required |
| Automated tests | 32 repeated | CV | tests, legacy_v2 | distinct V3 tests and original 32 rerun, see report |
| Learning resources | references | PI | PROJECT_REPORT | official docs reviewed; individual YouTube videos not verified |

## Manual acceptance checklist
- [ ] Install voice and AI dependencies; select available voice and model.
- [ ] Verify microphone in English, Urdu and mixed speech; measure transcript and action accuracy.
- [ ] Verify actual repeated speech, interrupt, reminder alert while microphone active.
- [ ] Install Vosk model and verify with network disabled; compare auto language.
- [ ] Activate weather key; verify current and forecast in GUI/CLI.
- [ ] Configure Gemini or OpenAI key and model; verify conversation and rate limit behavior.
- [ ] Run Wikipedia verification with normal internet.
- [ ] Send one confirmed email to authorized test inbox; confirm receipt.
- [ ] Restart app with pending reminder, verify alert and snooze.
- [ ] Test GUI controls and approved application launches on target Windows system.
- [ ] Optional real HA test with authorized devices.
- [ ] Review remaining PI/NI items; do not declare all professional scope complete.
