NOVA V3.0.1 Windows compatibility patch

Close NOVA GUI and CLI before applying. Extract the ZIP directly into the existing NOVA_V3 directory (the folder containing app.py). Merge nova and tests and replace the three existing files. The fourth file is a new regression suite. No changes to .env, .venv, runtime or user data.

Run: python -m unittest discover -s tests -v
Expected: Ran 211 tests ... OK.

Fixes: assistant-owned logger and explicit handler release; idempotent close even after exit; explicit UTF-8 in the knowledge test. The original assertion was retained. Four additional regression tests. All 211 tests passed on Linux, including non-UTF-8 locale test if marked OK in the attached report. Actual Windows retest remains pending.
