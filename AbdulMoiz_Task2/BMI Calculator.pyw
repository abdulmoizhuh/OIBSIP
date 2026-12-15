"""Double-click on Windows to start the project without a console."""

import subprocess
import sys
from pathlib import Path
from tkinter import messagebox

folder = Path(__file__).resolve().parent
pythonw = folder / ".venv" / "Scripts" / "pythonw.exe"

try:
    if pythonw.is_file() and Path(sys.prefix) != folder / ".venv":
        subprocess.Popen([str(pythonw), str(Path(__file__).resolve())], cwd=folder)
    else:
        from bmi_gui import main
        main()
except ImportError as error:
    messagebox.showerror("BMI Calculator", f"{error}\n\nInstall the dependencies in requirements.txt "
                         "using the setup steps in README.md.")
except OSError as error:
    messagebox.showerror("BMI Calculator", f"Could not start the app.\n\n{error}")
