"""Exercise real Tk widgets with a simulated clipboard."""

import unittest
from unittest.mock import patch

try:
    import tkinter as tk
    import main
except ImportError as error:
    raise unittest.SkipTest(f"Tkinter required for desktop tests: {error}") from error


class GuiTests(unittest.TestCase):
    def setUp(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"No graphical display: {error}")
        self.addCleanup(root.destroy)
        root.withdraw()
        self.app = main.PasswordApp(root)
        clipboard = patch("main.pyperclip")
        self.clipboard = clipboard.start()
        self.addCleanup(clipboard.stop)
        self.clipboard.PyperclipException = RuntimeError

    def test_generate_and_copy(self):
        app = self.app
        self.clipboard.copy.assert_not_called()
        self.assertFalse(app.history)
        app.generate_button.invoke()
        self.assertEqual(len(app.output.get()), 16)
        self.assertEqual(app.rating.cget("text"), "Strong")
        self.clipboard.copy.assert_called_once_with(app.output.get())
        app.copy_button.invoke()
        self.assertEqual(self.clipboard.copy.call_count, 2)
        self.clipboard.copy.assert_called_with(app.output.get())

    def test_validation_preserves_last_result(self):
        app = self.app
        app.generate()
        first = app.current.get()
        for text in ("", "ABC", "-5", "7", "16.5"):
            app.length.set(text)
            app.generate()
            self.assertIn("whole number", app.status.cget("text"))
        app.length.set("8")
        for var in app.types.values():
            var.set(False)
        app.generate()
        self.assertIn("at least two", app.status.cget("text"))
        app.types["Numbers"].set(True)
        app.generate()
        self.assertEqual(list(app.history), [first])
        self.clipboard.copy.assert_called_once_with(first)
        app.types["Uppercase"].set(True)
        app.exclude.set(True)
        app.generate()
        self.assertRegex(app.current.get(), r"^[A-HJ-NP-Z2-9]{8}$")
        self.assertEqual(app.rating.cget("text"), "Weak")

    def test_five_recent_results_mask_history_copy_and_clear(self):
        app = self.app
        generated = []
        for length in range(12, 19):
            app.length.set(str(length))
            app.generate()
            generated.append(app.current.get())
        self.assertEqual(list(app.history), generated[-5:][::-1])
        self.assertEqual([field.get() for _, field, _ in app.rows], list(app.history))
        app.hidden.set(True)
        app._toggle_visibility()
        self.assertTrue(app.output.cget("show"))
        self.assertTrue(all(field.cget("show") for _, field, _ in app.rows))
        app.rows[4][2].invoke()
        self.clipboard.copy.assert_called_with(generated[-5])
        app.clear_button.invoke()
        self.assertFalse(app.history)
        self.assertEqual(app.current.get(), "")
        self.assertTrue(all(not field.get() for _, field, _ in app.rows))
        self.assertEqual(app.copy_button.cget("state"), "disabled")
        self.assertEqual(self.clipboard.copy.call_count, 8)

    def test_clipboard_failure_keeps_result_available(self):
        self.clipboard.copy.side_effect = RuntimeError("Unavailable")
        self.app.generate()
        self.assertIn("Clipboard unavailable", self.app.status.cget("text"))
        self.assertTrue(self.app.current.get())

    def test_missing_pyperclip_uses_tk(self):
        with (
            patch("main.pyperclip", None),
            patch.object(self.app.root, "clipboard_clear") as clear,
            patch.object(self.app.root, "clipboard_append") as append,
        ):
            self.app.generate()
        clear.assert_called_once_with()
        append.assert_called_once_with(self.app.current.get())
        self.assertIn("copied", self.app.status.cget("text"))


if __name__ == "__main__":
    unittest.main()
