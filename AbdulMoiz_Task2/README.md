# Task 2 · BMI Calculator

**Author:** Abdul Moiz  
**Program:** Oasis Infobyte Internship (OIBSIP)  
**Task:** 2

Calculate a metric BMI from a weight and height. The command-line version uses only the Python standard library. The desktop version adds a Tkinter form, colour-coded results, named profiles, local SQLite storage and an embedded Matplotlib trend chart.

![Desktop app with fictional records](preview.png)

## Run on Windows

If the project already has a configured `.venv` folder, double-click **BMI Calculator.pyw** to open the desktop app. The launcher uses the project's Python interpreter without opening a console.

For a fresh copy, extract the ZIP or clone the repository and open `AbdulMoiz_Task2` in a writable folder. Use Python 3.10 or later with Tcl/Tk and pip. This project was tested on Windows with Python 3.12.10. In PowerShell, open the extracted folder and run the following once for the desktop version.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then double-click **BMI Calculator.pyw**. To start it from PowerShell for troubleshooting, run `.\.venv\Scripts\python.exe bmi_gui.py`.

For the beginner version, run the following from the project folder. No package installation is needed.

```powershell
python bmi_cli.py
```

```text
Enter weight (kg): 70
Enter height (m): 1.75
BMI: 22.86
Category: Normal
```

On Linux or macOS, use `python3 -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python bmi_gui.py`. The desktop app needs a graphical session and a Tk-enabled Python installation. Run `python3 -m tkinter` to check whether Tk opens.

## Use the desktop app

1. Choose a profile or select **+ New profile**. Names must be unique, ignoring case, and can contain up to 32 printable characters. You can also calculate without a profile.
2. Enter kilograms and metres. Keep today's date or enter a past date in `YYYY-MM-DD` format. A blank date means today.
3. Click **Calculate** or press Enter in a field. Editing any input clears the previous result.
4. Click **Save record** to keep this result. If no profile is selected, the app prompts for a new name. To save under an existing name, choose it from **Profile** before saving.
5. Open a profile to see its history, newest first. The chart shows one point per reading from oldest to newest, with equal spacing between entries. Readings from the same day appear in the order saved. The change compares the two most recent readings.
6. To remove a mistake, select a row, click **Delete selected** and confirm. **Clear** resets the form and leaves records intact.

## Calculation and validation

Both interfaces use `BMI = weight_kg / (height_m ** 2)`. The category uses the unrounded result. Only the displayed number is rounded to two decimal places. For example, a result of 24.999 displays as 25.00 and stays in the Normal category.

| BMI | Category | Colour |
| --- | --- | --- |
| Below 18.5 | Underweight | Blue |
| 18.5 to below 25 | Normal | Green |
| 25 to below 30 | Overweight | Amber |
| 30 or above | Obese | Red |

These are the project's labels for the [CDC adult BMI ranges](https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html). They apply to adults aged 20 and older. BMI is a screening measure. A clinician can interpret it alongside other health information.

Both interfaces reject blank, nonnumeric, nonfinite, zero and negative measurements. To catch unit mistakes, the app accepts 0.01–2,000 kg and 0.1–3 m. Enter 1.75 for a height of 175 cm. The command line repeats the invalid prompt. The desktop app explains the problem and keeps your entries.

## Storage and troubleshooting

The desktop app creates `data/bmi.sqlite3` next to the source files. It saves profile names, dates, weights and heights and recalculates BMI from the stored values. The command-line version saves nothing.

Profiles separate records within the app. Anyone with access to the database file can read them. The file is unencrypted. Close the app before backing it up, and leave the data folder out of project submissions.

If a database operation fails, the app shows the error and file path. Check folder permissions, available space and whether another program has locked the file. A failed save leaves the result available for retry. If the file is damaged, keep a copy before restoring a backup. Calculations can still run without storage.

## Verify the project

Run all tests in a graphical session after installing the desktop dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

For the calculator, CLI and database tests alone, use `python -m unittest -v test_bmi`. The tests use temporary databases. GUI tests skip when Tk cannot open a display.

| File | Purpose |
| --- | --- |
| `bmi.py` | Shared validation, decimal arithmetic and classification |
| `bmi_cli.py` | Beginner console prompts and output |
| `BMI Calculator.pyw` | Windows desktop launcher |
| `bmi_gui.py` | Tkinter form, profiles, history and error messages |
| `storage.py` | SQLite transactions and date checks |
| `trend.py` | Embedded Matplotlib line chart |
| `test_bmi.py`, `test_gui.py` | Automated tests |
| `requirements.txt` | Desktop Python dependency |

## Learning references

- [Python BMI calculator walkthrough](https://www.youtube.com/watch?v=QxhBWDyA2Ec)
- [Getting started with Tkinter](https://www.pythonguis.com/tutorials/create-gui-tkinter/) and [Python's official Tkinter layout documentation](https://docs.python.org/3/library/tkinter.html)
- [Matplotlib line plots](https://www.pythontutor.co.uk/matplotlib-tutorial/matplotlib-line-plots/) and [embedding a Matplotlib figure in Tk](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html)
- [Python SQLite tutorial and connection handling](https://docs.python.org/3/library/sqlite3.html#tutorial)
