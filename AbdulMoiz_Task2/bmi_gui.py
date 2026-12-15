"""Desktop BMI calculator with named profiles, local history and trends."""

from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from bmi import calculate
from storage import Database, StorageError, measurement_date
from trend import Trend

BG = "#F1F5F7"
INK = "#163445"
MUTED = "#536979"
TEAL = "#00796D"
PALE = "#E3F5F1"
LINE = "#DCE6EA"
WHITE = "#FFFFFF"
RANGES = {
    "Underweight": ("#2168AA", "#5A9EDB", "Below 18.5"),
    "Normal": ("#08734E", "#26AF82", "18.5 to < 25"),
    "Overweight": ("#995600", "#EDAA39", "25 to < 30"),
    "Obese": ("#BA3546", "#DE6370", "30 or above"),
}


def font(size=14, bold=False):
    return ("Segoe UI", -size, "bold" if bold else "normal")


def label(parent, text, size=14, color=INK, bold=False, **kwargs):
    return tk.Label(parent, text=text, font=font(size, bold), fg=color,
                    bg=parent["bg"], padx=0, pady=0, **kwargs)


def button(parent, text, action, bg=PALE, fg=TEAL):
    return tk.Button(parent, text=text, command=action, font=font(14, True),
                     fg=fg, bg=bg, relief="flat", borderwidth=0, padx=12, pady=7,
                     cursor="hand2", disabledforeground="#728792",
                     activebackground="#005E55", activeforeground=WHITE)


def card(parent):
    return tk.Frame(parent, bg=WHITE, highlightthickness=1,
                    highlightbackground=LINE, highlightcolor=LINE, padx=20, pady=12)


def field(parent, variable, unit):
    box = tk.Frame(parent, bg="#F8FAFB", highlightbackground="#CDDBE1", highlightcolor=TEAL, highlightthickness=1)
    entry = tk.Entry(box, textvariable=variable, width=8, font=font(16),
                     relief="flat", bg=box["bg"], fg=INK, insertbackground=TEAL)
    label(box, unit, 13, MUTED).pack(side="right", padx=(0, 10))
    entry.pack(fill="x", expand=True, padx=10, pady=5)
    entry.bind("<FocusIn>", lambda _: box.configure(highlightbackground=TEAL))
    entry.bind("<FocusOut>", lambda _: box.configure(highlightbackground="#CDDBE1"))
    return box, entry


class App:
    def __init__(self, root, db):
        self.root, self.db = root, db
        self.profile = None
        self.result = None
        self.saved = False
        self.weight = tk.StringVar(root)
        self.height = tk.StringVar(root)
        self.day = tk.StringVar(root, date.today().isoformat())
        root.title("BMI Calculator")
        root.configure(bg=BG)
        root.minsize(900, 600)
        width = max(900, min(1080, root.winfo_screenwidth() - 45))
        height = max(600, min(730, root.winfo_screenheight() - 105))
        root.geometry(f"{width}x{height}")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TCombobox", padding=7, arrowsize=14, bordercolor=LINE)
        style.map("TCombobox", fieldbackground=[("readonly", WHITE)],
                  foreground=[("readonly", INK)], selectbackground=[("readonly", WHITE)],
                  selectforeground=[("readonly", INK)])
        style.configure("Treeview", font=font(13), rowheight=31, background=WHITE,
                        fieldbackground=WHITE, borderwidth=0, foreground=INK)
        style.configure("Treeview.Heading", font=font(13, True), padding=(0, 6),
                        foreground=MUTED, background=BG, relief="flat")
        style.map("Treeview", background=[("selected", TEAL)],
                  foreground=[("selected", WHITE)])

        header = tk.Frame(root, bg=WHITE, padx=24, pady=10)
        header.pack(fill="x")
        logo = tk.Canvas(header, width=38, height=38, bg=TEAL, highlightthickness=0)
        logo.pack(side="left")
        logo.create_line(5, 20, 12, 20, 16, 9, 22, 29, 26, 17, 29, 20, 34, 20,
                         fill=WHITE, width=3, joinstyle="round")
        label(header, "BMI Calculator", 23, bold=True).pack(side="left", padx=12)
        button(header, "+  New profile", self.new_profile).pack(side="right")
        self.selector = ttk.Combobox(header, state="readonly", width=20, font=font())
        self.selector.pack(side="right", padx=12)
        self.selector.bind("<<ComboboxSelected>>", self.switch_profile)
        label(header, "Profile", 14, MUTED, True).pack(side="right")
        tk.Frame(root, bg=LINE, height=1).pack(fill="x")

        body = tk.Frame(root, bg=BG)
        body.pack(expand=True, fill="both", padx=22, pady=(13, 0))
        body.columnconfigure(0, minsize=345, weight=1)
        body.columnconfigure(1, minsize=495, weight=3)
        body.rowconfigure(0, weight=1, uniform="row")
        body.rowconfigure(1, weight=1, uniform="row")
        left = card(body)
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 16))
        self.build_form(left)

        top = card(body)
        top.grid(row=0, column=1, sticky="nsew", pady=(0, 8))
        line = tk.Frame(top, bg=WHITE)
        line.pack(fill="x")
        label(line, "BMI trend", 19, bold=True).pack(side="left")
        self.change = label(line, "", 13, MUTED)
        self.change.pack(side="right")
        self.trend = Trend(top)
        self.trend.pack(expand=True, fill="both")
        bottom = card(body)
        bottom.grid(row=1, column=1, sticky="nsew", pady=(8, 0))
        self.build_history(bottom)

        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", padx=23, pady=6)
        label(footer, "For adults 20+   •   BMI is a screening measure.", 12, MUTED).pack(side="left")
        self.status = label(footer, "", 12, MUTED)
        self.status.pack(side="right")
        self.reset_result()
        self.reload_profiles()
        self.refresh()
        self.weight_entry.focus_set()

    def build_form(self, panel):
        line = tk.Frame(panel, bg=WHITE)
        line.pack(fill="x")
        label(line, "Measurement", 19, bold=True).pack(side="left")
        button(line, "Clear", self.clear, WHITE).pack(side="right")
        inputs = tk.Frame(panel, bg=WHITE)
        inputs.pack(fill="x", pady=(6, 8))
        inputs.columnconfigure((0, 1), weight=1, uniform="fields")
        for col, (name, variable, unit) in enumerate([
                ("Weight", self.weight, "kg"), ("Height", self.height, "m")]):
            gap = (0, 6) if col == 0 else (6, 0)
            label(inputs, name, 14, bold=True).grid(row=0, column=col, sticky="w", padx=gap)
            frame, entry = field(inputs, variable, unit)
            frame.grid(row=1, column=col, sticky="ew", padx=gap, pady=(5, 0))
            if col == 0:
                self.weight_entry = entry
            entry.bind("<Return>", self.calculate)
            variable.trace_add("write", self.reset_result)

        date_line = tk.Frame(panel, bg=WHITE)
        date_line.pack(fill="x")
        label(date_line, "Date", 14, bold=True).pack(side="left", padx=(0, 12))
        date_box, date_entry = field(date_line, self.day, "YYYY-MM-DD")
        date_box.pack(side="right", expand=True, fill="x")
        date_entry.bind("<Return>", self.calculate)
        self.day.trace_add("write", self.reset_result)
        self.calculate_btn = button(panel, "Calculate", self.calculate, TEAL, WHITE)
        self.calculate_btn.pack(fill="x", pady=(10, 0))
        tk.Frame(panel, height=1, bg=LINE).pack(fill="x", expand=True, pady=6)

        label(panel, "Your BMI", 15, bold=True).pack(anchor="w")
        summary = tk.Frame(panel, bg=WHITE)
        summary.pack(fill="x")
        self.number = label(summary, "", 35, bold=True)
        self.number.pack(side="left")
        self.category = label(summary, "", 15, bold=True)
        self.category.pack(side="right")

        scale = tk.Frame(panel, bg=WHITE)
        scale.pack(fill="x", pady=(3, 8))
        self.bars = {}
        for name, (_, shade, interval) in RANGES.items():
            bar = tk.Frame(scale, height=6, bg=shade)
            bar.pack(side="left", fill="x", expand=True, padx=1)
            self.bars[name] = bar
            row = tk.Frame(panel, bg=WHITE)
            row.pack(fill="x", pady=1)
            dot = tk.Canvas(row, height=12, width=12, highlightthickness=0, bg=WHITE)
            dot.pack(side="left", padx=(1, 8))
            dot.create_oval(1, 1, 10, 10, fill=shade, outline="")
            label(row, name, 13).pack(side="left")
            label(row, interval, 13, MUTED).pack(side="right")
        self.save_btn = button(panel, "Save record", self.save)
        self.save_btn.pack(fill="x", side="bottom", pady=(10, 0))

    def build_history(self, panel):
        header = tk.Frame(panel, bg=WHITE)
        header.pack(fill="x", pady=(0, 7))
        label(header, "History", 19, bold=True).pack(side="left")
        self.count = label(header, "", 13, MUTED)
        self.count.pack(side="left", padx=10)
        self.delete_btn = button(header, "Delete selected", self.delete, WHITE, "#B43446")
        self.delete_btn.pack(side="right")
        self.delete_btn.configure(state="disabled")
        area = tk.Frame(panel, bg=WHITE)
        area.pack(expand=True, fill="both")
        columns = {"Date": 106, "Weight (kg)": 94, "Height (m)": 90, "BMI": 60, "Category": 110}
        self.table = ttk.Treeview(area, columns=list(columns), show="headings",
                                  height=2, selectmode="browse")
        for name, width in columns.items():
            self.table.heading(name, text=name)
            self.table.column(name, width=width, minwidth=50, anchor="center")
        self.table.tag_configure("stripe", background="#F6F9FA")
        scroll = ttk.Scrollbar(area, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection_changed)
        self.empty = label(area, "Saved records will appear here.", 14, MUTED)

    def selection_changed(self, event):
        self.delete_btn.configure(state="normal" if self.table.selection() else "disabled")

    def reset_result(self, *_):
        self.result = None
        self.saved = False
        self.number.configure(text="—", fg=MUTED)
        self.category.configure(text="")
        self.save_btn.configure(text="Save record", state="disabled")
        for name, bar in self.bars.items():
            bar.configure(bg=RANGES[name][1])

    def clear(self):
        self.weight.set("")
        self.height.set("")
        self.day.set(date.today().isoformat())
        self.weight_entry.focus_set()

    def calculate(self, event=None):
        try:
            result = calculate(self.weight.get(), self.height.get())
            measurement_date(self.day.get())
        except ValueError as error:
            messagebox.showerror("Check measurement", str(error), parent=self.root)
            return
        self.result = result
        color = RANGES[result.category][0]
        self.number.configure(text=f"{result.bmi:.2f}", fg=color)
        self.category.configure(text=result.category, fg=color)
        for name, bar in self.bars.items():
            bar.configure(bg=RANGES[name][1] if name == result.category else LINE)
        if not self.saved:
            self.save_btn.configure(state="normal")

    def storage_error(self, action, error):
        self.status.configure(text="Storage unavailable  •  Check database access", fg="#BA3546")
        messagebox.showerror("Storage error", f"Could not {action}.\n\n{error}\n\n"
                             f"Check access to {self.db.path} and try again.", parent=self.root)

    def reload_profiles(self):
        try:
            self.db.initialize()
            names = self.db.profiles()
        except StorageError as error:
            self.storage_error("load profiles", error)
            self.selector.set("Select profile")
            self.selector.configure(postcommand=self.reload_profiles)
            return
        self.selector.configure(values=names, postcommand="")
        self.selector.set(self.profile or "Select profile")
        self.status.configure(text="Local SQLite storage", fg=MUTED)

    def new_profile(self):
        name = simpledialog.askstring("New profile", "Profile name", parent=self.root)
        if name is None:
            return False
        try:
            self.db.initialize()
            profile = self.db.add_profile(name)
        except ValueError as error:
            messagebox.showerror("Check profile name", str(error), parent=self.root)
            return False
        except StorageError as error:
            self.storage_error("create profile", error)
            return False
        if self.profile:
            self.clear()
        self.profile = profile
        self.reload_profiles()
        self.refresh()
        return True

    def switch_profile(self, event):
        name = self.selector.get()
        if self.profile and self.profile != name:
            self.clear()
        self.profile = name
        self.refresh()

    def refresh(self):
        rows = []
        failed = False
        if self.profile:
            try:
                rows = self.db.history(self.profile)
                self.status.configure(text="Local SQLite storage", fg=MUTED)
            except StorageError as error:
                failed = True
                self.storage_error("load history", error)
        self.table.delete(*self.table.get_children())
        for i, record in enumerate(reversed(rows)):
            m = record.measurement
            self.table.insert("", "end", iid=str(record.id), tags=("stripe",) if i % 2 else (),
                              values=(record.day.strftime("%d %b %Y"), str(m.weight),
                                      str(m.height), f"{m.bmi:.2f}", m.category))
        self.count.configure(text=f"{len(rows)} record{'s' if len(rows) != 1 else ''}" if not failed else "")
        self.empty.place_forget()
        if not rows:
            text = "Saved records will appear here." if self.profile else "Select or create a profile to see its records."
            self.empty.configure(text="History unavailable" if failed else text)
            self.empty.place(relx=0.5, rely=0.62, anchor="center")
        self.trend.draw(rows, failed)
        if len(rows) >= 2:
            delta = rows[-1].measurement.bmi - rows[-2].measurement.bmi
            self.change.configure(text=f"{delta:+.2f} since previous entry")
        else:
            self.change.configure(text="By entry" if rows else "")

    def save(self):
        if not self.result or self.saved:
            return
        if not self.profile and not self.new_profile():
            return
        try:
            self.db.save(self.profile, measurement_date(self.day.get()), self.result)
        except StorageError as error:
            self.storage_error("save record", error)
            return
        self.saved = True
        self.save_btn.configure(text="Record saved", state="disabled")
        self.refresh()

    def delete(self):
        selected = self.table.selection()
        if selected and messagebox.askyesno("Delete record", "Delete this measurement permanently?",
                                           parent=self.root):
            try:
                self.db.delete(self.profile, int(selected[0]))
            except StorageError as error:
                self.storage_error("delete record", error)
                return
            self.refresh()


def main():
    root = tk.Tk()
    App(root, Database(Path(__file__).resolve().parent / "data" / "bmi.sqlite3"))
    root.mainloop()


if __name__ == "__main__":
    main()
