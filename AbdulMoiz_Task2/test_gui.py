"""Exercise real Tk controls using a temporary database on a desktop."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from bmi_gui import App, Database, RANGES, StorageError


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError as error:
            raise unittest.SkipTest(f"A working Tk desktop is required: {error}") from error
        cls.root.withdraw()
        cls.addClassCleanup(cls.root.destroy)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = Database(Path(temp.name) / "test.sqlite3")
        self.window = tk.Toplevel(self.root)
        self.window.withdraw()
        self.addCleanup(self.window.destroy)
        self.app = App(self.window, db)
        self.addCleanup(self.window.update)
        self.app.height.set("1.75")
        self.app.weight.set("70")

    def test_color_invalid_input_and_edit(self):
        app = self.app
        app.calculate_btn.invoke()
        self.assertEqual(app.number["text"], "22.86")
        self.assertEqual(app.category["fg"], RANGES["Normal"][0])
        app.weight.set("100")
        self.assertEqual(app.save_btn["state"], "disabled")
        app.calculate_btn.invoke()
        self.assertEqual(app.category["text"], "Obese")
        self.assertEqual(app.category["fg"], RANGES["Obese"][0])
        app.height.set("0")
        with patch("bmi_gui.messagebox.showerror") as error:
            app.calculate_btn.invoke()
            error.assert_called_once()
        self.assertIsNone(app.result)

    def test_save_switch_chart_and_delete(self):
        app = self.app
        app.calculate_btn.invoke()
        with patch("bmi_gui.simpledialog.askstring", return_value="Alex"):
            app.save_btn.invoke()
        self.assertEqual(app.save_btn["state"], "disabled")
        app.weight.set("74")
        app.calculate_btn.invoke()
        app.save_btn.invoke()
        self.assertEqual(len(app.table.get_children()), 2)
        line = app.trend.axes.lines[0]
        self.assertEqual(len(line.get_ydata()), 2)
        self.assertAlmostEqual(line.get_ydata()[0], 70 / 1.75 ** 2)
        with patch("bmi_gui.simpledialog.askstring", return_value="Sam"):
            app.new_profile()
        self.assertFalse(app.table.get_children())
        self.assertFalse(app.weight.get())
        app.selector.set("Alex")
        app.switch_profile(None)
        self.assertEqual(len(app.table.get_children()), 2)
        app.table.selection_set(app.table.get_children()[0])
        with patch("bmi_gui.messagebox.askyesno", return_value=True):
            app.delete()
        self.assertEqual(len(app.db.history("Alex")), 1)

    def test_database_failure_then_retry(self):
        app = self.app
        with patch("bmi_gui.simpledialog.askstring", return_value="Taylor"):
            app.new_profile()
        app.calculate_btn.invoke()
        with patch.object(app.db, "save", side_effect=StorageError("locked")), \
                patch("bmi_gui.messagebox.showerror") as error:
            app.save_btn.invoke()
            error.assert_called_once()
        self.assertFalse(app.saved)
        app.save_btn.invoke()
        self.assertTrue(app.saved)
        with patch.object(app.db, "history", side_effect=StorageError("read error")), \
                patch("bmi_gui.messagebox.showerror") as error:
            app.refresh()
            error.assert_called_once()
            self.assertFalse(app.table.get_children())
        app.refresh()
        self.assertEqual(len(app.table.get_children()), 1)


if __name__ == "__main__":
    unittest.main()
