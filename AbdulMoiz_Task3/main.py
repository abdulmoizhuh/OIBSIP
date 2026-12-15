"""Tkinter password generator. Run with python main.py."""

import tkinter as tk
from collections import deque
from tkinter import ttk

try:
    import pyperclip
except ImportError:
    pyperclip = None

from generator import (
    AMBIGUOUS,
    CHARACTER_TYPES,
    DEFAULT_LENGTH,
    MAX_LENGTH,
    MIN_LENGTH,
    generate_password,
    parse_length,
    password_strength,
)

NAVY = "#14263D"
FIELD = "#213852"
TEAL = "#007465"
MINT = "#67E6C4"
MUTED = "#53667B"
LINE = "#DAE3EA"
WHITE = "#FFFFFF"
FONT = ("Segoe UI", 11)
BOLD = ("Segoe UI", 11, "bold")
SMALL = ("Segoe UI", 10)
HISTORY_SIZE = 5
STRENGTH = {"Weak": (1, "#FF9689"), "Medium": (2, "#FFD074"), "Strong": (3, MINT)}


def button(parent, text, command, bg=WHITE, fg=TEAL, hover="#E4F5F1"):
    return tk.Button(
        parent, text=text, command=command, font=BOLD, cursor="hand2",
        bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
        relief="flat", borderwidth=0, highlightthickness=0, padx=10, pady=5,
    )


def password_field(parent, value, size, background, foreground):
    return tk.Entry(
        parent, textvariable=value, width=1, state="readonly", relief="flat",
        font=("Consolas", size), readonlybackground=background, fg=foreground,
        selectbackground=TEAL, selectforeground=WHITE, exportselection=False,
    )


class PasswordApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Password Generator")
        root.configure(bg=WHITE)
        root.option_add("*Font", FONT)
        root.option_add("*Label.Background", WHITE)
        root.option_add("*Label.Foreground", NAVY)
        style = ttk.Style(root)
        style.configure("TCheckbutton", font=FONT, background=WHITE, foreground=NAVY)
        style.map("TCheckbutton", background=[("active", WHITE)])

        self.length = tk.StringVar(root, str(DEFAULT_LENGTH))
        self.types = {name: tk.BooleanVar(root, True) for name in CHARACTER_TYPES}
        self.exclude = tk.BooleanVar(root)
        self.hidden = tk.BooleanVar(root)
        self.current = tk.StringVar(root)
        self.history = deque(maxlen=HISTORY_SIZE)
        self._build_header()
        body = tk.Frame(root, bg=WHITE)
        body.pack(fill="both", expand=True, padx=26, pady=22)
        body.columnconfigure(2, weight=1)
        self._build_controls(body)
        tk.Frame(body, width=1, bg=LINE).grid(row=0, column=1, sticky="ns", padx=24)
        self._build_history(body)
        self._refresh_results()

        root.bind("<Return>", self._on_enter)
        root.update_idletasks()
        width = max(820, root.winfo_reqwidth() + 120)
        height = root.winfo_reqheight()
        root.minsize(width, height)
        root.resizable(True, False)
        root.geometry(f"{width}x{height}")

    def _build_header(self):
        top = tk.Frame(self.root, bg=NAVY, padx=26, pady=18)
        top.pack(fill="x")
        title = tk.Frame(top, bg=NAVY)
        title.pack(fill="x")
        lock = tk.Canvas(title, width=30, height=32, bg=NAVY, highlightthickness=0)
        lock.pack(side="left", padx=(0, 9))
        lock.create_arc(7, 3, 23, 23, start=0, extent=180, style="arc", outline=MINT, width=3)
        lock.create_rectangle(3, 12, 27, 29, fill=MINT, outline="")
        lock.create_oval(13, 17, 17, 21, fill=NAVY, outline="")
        lock.create_line(15, 20, 15, 24, fill=NAVY, width=2)
        tk.Label(title, text="Password Generator", font=("Segoe UI", 18, "bold"),
                 bg=NAVY, fg=WHITE).pack(side="left")
        self.meter = tk.Canvas(title, width=82, height=12, bg=NAVY, highlightthickness=0)
        self.meter.pack(side="right")
        self.rating = tk.Label(title, bg=NAVY, font=BOLD)
        self.rating.pack(side="right", padx=10)

        output = tk.Frame(top, bg=FIELD, padx=12, pady=9)
        output.pack(fill="x", pady=(16, 8))
        self.copy_button = button(output, "Copy to Clipboard", self.copy_current,
                                  MINT, NAVY, "#97F1D9")
        self.copy_button.configure(disabledforeground="#406459")
        self.copy_button.pack(side="right")
        self.output = password_field(output, self.current, 17, FIELD, WHITE)
        self.output.pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.placeholder = tk.Label(output, text="Your password will appear here",
                                    font=("Segoe UI", 13), bg=FIELD, fg="#B7CADC")
        self.status = tk.Label(top, font=SMALL, bg=NAVY, anchor="w")
        self.status.pack(fill="x")

    def _build_controls(self, parent):
        panel = tk.Frame(parent, bg=WHITE)
        panel.grid(row=0, column=0, sticky="nsew")
        heading = tk.Frame(panel, bg=WHITE)
        heading.pack(fill="x")
        tk.Label(heading, text="Password length", font=BOLD).pack(side="left")
        tk.Label(heading, text=f"{MIN_LENGTH}–{MAX_LENGTH}", font=SMALL,
                 fg=MUTED).pack(side="right")
        length_row = tk.Frame(panel, bg=WHITE)
        length_row.pack(fill="x", pady=(8, 16))
        self.spinbox = ttk.Spinbox(
            length_row, from_=MIN_LENGTH, to=MAX_LENGTH, textvariable=self.length,
            width=6, justify="center", font=("Consolas", 14), increment=1,
        )
        self.spinbox.pack(side="left", fill="y", padx=(0, 8))
        for preset in (12, 16, 24, 32):
            shortcut = button(length_row, str(preset), lambda n=preset: self.length.set(str(n)),
                              "#EDF4F7", NAVY, "#D9E7EE")
            shortcut.pack(side="left", padx=3)

        heading = tk.Frame(panel, bg=WHITE)
        heading.pack(fill="x")
        tk.Label(heading, text="Character types", font=BOLD).pack(side="left")
        tk.Label(heading, text="Select at least 2", font=SMALL, fg=MUTED).pack(side="right")
        grid = tk.Frame(panel, bg=WHITE)
        grid.pack(fill="x", pady=(6, 10))
        for index, (name, var) in enumerate(self.types.items()):
            example = ("A-Z", "a-z", "0-9", "!@#")[index]
            ttk.Checkbutton(grid, text=f"{name}  {example}", variable=var).grid(
                row=index // 2, column=index % 2, sticky="w", padx=(0, 14), pady=5,
            )
        tk.Frame(panel, height=1, bg=LINE).pack(fill="x")
        ttk.Checkbutton(panel, text=f"Exclude similar characters   {' '.join(AMBIGUOUS)}",
                        variable=self.exclude).pack(anchor="w", pady=(12, 17))
        self.generate_button = button(panel, "Generate Password", self.generate,
                                      TEAL, WHITE, "#005E52")
        self.generate_button.configure(pady=10)
        self.generate_button.pack(fill="x", side="bottom")

    def _build_history(self, parent):
        self.panel = tk.Frame(parent, bg=WHITE)
        self.panel.grid(row=0, column=2, sticky="nsew")
        heading = tk.Frame(self.panel, bg=WHITE)
        heading.pack(fill="x")
        tk.Label(heading, text="Session history", font=BOLD).pack(side="left")
        self.clear_button = button(heading, "Clear all", self.clear)
        self.clear_button.configure(font=SMALL, pady=1)
        self.clear_button.pack(side="right")
        tk.Label(self.panel, text=f"Last {HISTORY_SIZE} passwords, newest first", fg=MUTED,
                 font=SMALL).pack(anchor="w", pady=(2, 8))
        ttk.Checkbutton(self.panel, text="Hide passwords", variable=self.hidden,
                        command=self._toggle_visibility).pack(side="bottom", anchor="w", pady=(10, 0))
        self.rows = []
        for index in range(HISTORY_SIZE):
            row = tk.Frame(self.panel, bg=WHITE)
            row.pack(fill="x", expand=True)
            tk.Frame(row, height=1, bg=LINE).pack(side="bottom", fill="x")
            value = tk.StringVar(self.root)
            copy = button(row, "Copy", lambda i=index: self.copy_history(i))
            copy.configure(font=SMALL)
            copy.pack(side="right")
            field = password_field(row, value, 12, WHITE, NAVY)
            field.pack(side="left", fill="x", expand=True)
            self.rows.append((value, field, copy))
        self.empty = tk.Label(self.panel, text="No passwords yet", fg=MUTED, padx=12, pady=6)

    def _on_enter(self, event):
        if isinstance(event.widget, tk.Button):
            event.widget.invoke()
        else:
            self.generate()
        return "break"

    def _message(self, text, error=False):
        self.status.configure(text=text, fg="#FFB4A8" if error else "#CCDCEB")

    def generate(self):
        try:
            length = parse_length(self.length.get())
            selected = [name for name, var in self.types.items() if var.get()]
            password = generate_password(length, selected, self.exclude.get())
        except ValueError as error:
            self._message(str(error), error=True)
            return
        self.history.appendleft(password)
        self._refresh_results()
        self.copy_current()

    def _refresh_results(self):
        password = self.history[0] if self.history else ""
        self.current.set(password)
        self.output.xview_moveto(0)
        state = "normal" if password else "disabled"
        self.copy_button.configure(state=state)
        self.clear_button.configure(state=state)
        if password:
            self.placeholder.place_forget()
            self.empty.place_forget()
            rating = password_strength(password)
            level, color = STRENGTH[rating]
        else:
            self.placeholder.place(x=0, rely=0.5, anchor="w")
            self.empty.place(relx=0.5, rely=0.52, anchor="center")
            self._message("Generating a password automatically copies it to your clipboard.")
            rating, level, color = "Strength", 0, "#B7CADC"
        self.rating.configure(text=rating, fg=color)
        self.meter.delete("all")
        for i in range(3):
            self.meter.create_rectangle(i * 28, 3, i * 28 + 24, 9, outline="",
                                        fill=color if i < level else "#405A73")
        for i, (value, field, copy) in enumerate(self.rows):
            present = i < len(self.history)
            value.set(self.history[i] if present else "")
            field.xview_moveto(0)
            copy.configure(text="Copy" if present else "", state="normal" if present else "disabled")

    def _toggle_visibility(self):
        mask = "•" if self.hidden.get() else ""
        self.output.configure(show=mask)
        for _, field, _ in self.rows:
            field.configure(show=mask)

    def clear(self):
        self.history.clear()
        self._refresh_results()
        self._message("Session cleared. Your clipboard is unchanged.")

    def copy_current(self):
        if self.history:
            self.copy_history(0)

    def copy_history(self, index):
        password = self.history[index]
        failure = "Clipboard unavailable. Select the password and copy it manually."
        if pyperclip is None:
            # Keep the GUI usable when started outside the project environment.
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(password)
            except tk.TclError:
                self._message(failure, True)
                return
        else:
            try:
                pyperclip.copy(password)
            except (pyperclip.PyperclipException, OSError):
                self._message(failure, True)
                return
        label = "Password" if index == 0 else f"History item {index + 1}"
        self._message(f"{label} copied to clipboard.")


def main():
    root = tk.Tk()
    PasswordApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
