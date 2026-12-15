# User guide
GUI Assistant tab: type commands, or enable microphone. Stop speech clears queued speech and interrupts between utterance chunks, not necessarily instantly. Settings offers recognition language, installed system voice, rate, volume, theme, memory controls. Weather tab shows retrieved data. Reminders tab displays pending reminders; enter commands to add/edit/snooze/cancel. Email and Custom commands tabs invoke the assistant's stateful workflow. Activity tab displays diagnostic metadata. API provider and secrets are configured in .env. CLI voice commands use the same core; use --wake for phrase-based standby gate, `standby` to return to standby. With a compatible Vosk model configured, standby uses a separate constrained-grammar wake recognizer; without a model it falls back to online phrase gating. Acoustic accuracy remains unverified. Auto language mode compares available English/Urdu Google transcript confidence; not reliable for all mixed-language speech. Urdu TTS depends on installed voices and is not verified.

## Example commands
- Hello how are you? / Kya haal hai? / Abhi kitne baj rahe hain? / Aaj kya din hai?
- Could you please tell me what time it is? / Search for Python programming
- Wikipedia prime number / Wikipedia solar eclipse
- What is Python? / Who created it? / Explain Python loops / What is the capital of Japan?
- Tell me the weather in Lahore, Pakistan / Bahawalpur ka weather batao / Will it rain tomorrow in Islamabad?
- Remind me to study in one hour thirty minutes / Remind me at 2027-02-03 13:30 / Remind me tomorrow at 8 AM / Remind me at 8 AM every day
- List reminders / Cancel reminder 1 / Snooze reminder 1 for five minutes / Edit reminder 1 to tomorrow at 8 AM
- I want to send an email -> test recipient -> subject -> message -> confirm send (or edit subject/message/recipient or cancel)
- Good night NOVA / Introduce yourself / Whenever I say study mode, respond with Time to study. / Delete custom command study mode
- Whenever I say phrase one | phrase two, respond with Example response. (pipe separates aliases in text mode.) Confirm override if existing.
- Clear memory / Disable memory / Enable memory / Previous message
- Open YouTube / Open calculator / Open Visual Studio Code / Open Google Maps
- Smart home devices / Simulated devices / Simulate turn on light.desk -> confirm device
- Exit

Reminders use configured timezone (Asia/Karachi default). Relative seconds and fixed UTC intervals for recurrence; daylight-saving wall-clock changes are not fully handled. Reminders are restored and overdue items reported when restarted. They do NOT alert while app is closed. Use only one running instance per runtime folder. Snooze can reactivate a completed reminder. Editing via command changes due time; storage API also supports changing message. For arbitrary dates, type ISO date and time. Voice recognition may transcribe dates inconsistently.
