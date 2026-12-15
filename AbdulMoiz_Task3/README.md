# Task 3 · Random Password Generator

**Author:** Abdul Moiz  
**Internship:** Oasis Infobyte Internship Program (OIBSIP)  
**Task:** 03

Generate passwords in a Tkinter desktop app or an interactive Python terminal.
Both versions use the same rules and Python's `secrets` module.

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Tkinter desktop interface |
| `cli.py` | Interactive terminal interface |
| `generator.py` | Shared secure password generation and validation |
| `requirements.txt` | Optional clipboard integration dependency |
| `Launch Password Generator.cmd` | Windows launcher |
| `test_generator.py` | Generator and CLI tests |
| `test_gui.py` | Desktop UI tests |

## Run on Windows

Double-click **Launch Password Generator.cmd** to open the GUI. The launcher
uses the local virtual environment when present and otherwise runs `python`.
For the command-line version, open a terminal in this folder and run
`python cli.py`.

### Set up a fresh copy

Use Python 3.10 or later with Tkinter. Extract the ZIP before running the
project. These PowerShell commands install the clipboard dependency locally
and launch the desktop app.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux, use `python3 -m venv .venv`, then
`.venv/bin/python -m pip install -r requirements.txt` and
`.venv/bin/python main.py`. Some Linux installations need the system
packages for Tkinter and a clipboard provider such as `xclip` or `xsel`.
The CLI uses only the standard library.

## Desktop app

1. Type a length from **8 to 4096** in the spinbox, use its arrows, or pick
   a preset. The default is 16.
2. Select at least two of **Uppercase**, **Lowercase**, **Numbers** and
   **Symbols**. The symbol set is Python's ASCII `string.punctuation`.
3. Optionally exclude `0`, `O`, `1`, `l` and `I` to make passwords easier to read.
4. Click **Generate Password**. This replaces the clipboard contents with
   the new password. **Copy to Clipboard** copies it again. The app uses
   `pyperclip` and falls back to Tk's clipboard if that package is missing.
   Check the status message to see whether copying succeeded.
5. Generate again to reuse the settings. The output and meter describe the
   last generated password until a new one succeeds. For a long password,
   use the arrow keys or End inside the output field to scroll.

**Session history** holds the five most recent passwords, newest first.
Each row has its own **Copy** button. **Hide passwords** masks both the
current result and history. **Clear all** removes them from the window and
session. Closing the app ends the session. The app never writes passwords to
a file. The clipboard and any system clipboard history are separate and can
retain copied passwords after clearing or closing the app.

## Command line

Enter a length, then answer each question with `y` or `n`. Invalid lengths,
unrecognized answers and too few types trigger another prompt. After each
result, choose whether to generate again with new settings. Use Ctrl+C to
exit at any prompt. Passwords appear in the terminal and may remain in its
scrollback. The CLI leaves the clipboard alone.

## How generation works

`generator.py` builds an alphabet from the selected character sets. It uses
`secrets.choice` for each position and retries if any required set is absent.
Every accepted password has exactly the requested length and at least one
character from every selected set.

The strength indicator uses a simple length and diversity heuristic for
generated passwords. It cannot predict how long a password will resist guessing.

| Rating | Rule for valid results |
| --- | --- |
| Weak | 8–11 characters |
| Medium | 12–15 characters, or 16–19 with two types |
| Strong | 16–19 characters with at least three types, or 20+ with any valid selection |

## Tests

Run the complete suite from the project directory.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

`test_generator.py` checks all 11 valid combinations, filtering, validation,
strength and repeated CLI use. `test_gui.py` checks the Tkinter controls,
clipboard calls, failure handling, masking, clearing and the five-entry limit.
Clipboard calls are mocked so tests leave your clipboard untouched.
GUI tests need a display and are skipped when Tkinter or a display is unavailable.

## Privacy and security

Use unique, randomly generated passwords for each account. Prefer long passwords (for example, 20 or more characters where supported). The strength indicator is a heuristic, not a security guarantee. The GUI automatically copies new passwords to the clipboard; clear the clipboard and its history after use if needed. Do not commit actual passwords or screenshots containing them to GitHub.

## References

The implementation follows the [Python secrets documentation](https://docs.python.org/3/library/secrets.html)
for secure sampling and the [pyperclip usage guide](https://pypi.org/project/pyperclip/)
for clipboard integration.

YouTube tutorials located for the four requested topics include
[password generation with random and string](https://www.youtube.com/watch?v=gE7Iax2_fRQ),
[building a Tkinter password generator](https://www.youtube.com/watch?v=5Et306zhEik),
[choosing between random and secrets](https://www.youtube.com/watch?v=WUU2iJuktq4)
and [copying text with pyperclip](https://www.youtube.com/watch?v=NzyDax7QlsY).
Both versions use `secrets` for password generation.
