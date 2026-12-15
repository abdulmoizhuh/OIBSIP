"""Standard-library tests for math, CLI and SQLite. No real user data is used."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import bmi_cli
from bmi import calculate
from storage import Database, StorageError, measurement_date


class CalculatorTests(unittest.TestCase):
    def test_formula_and_output(self):
        result = calculate(" 70 ", "1.75")
        self.assertEqual(f"{result.bmi:.2f}", "22.86")
        self.assertEqual(result.category, "Normal")

    def test_boundaries_before_rounding(self):
        for value, expected in [
            ("18.499", "Underweight"), ("18.5", "Normal"),
            ("24.999", "Normal"), ("25", "Overweight"),
            ("29.999", "Overweight"), ("30", "Obese")
        ]:
            with self.subTest(value=value):
                self.assertEqual(calculate(value, "1").category, expected)
        self.assertEqual(calculate("72.25", "1.70").bmi, Decimal("25"))
        self.assertEqual(calculate("72.25", "1.70").category, "Overweight")

    def test_invalid_values(self):
        for value in ["", " ", "abc", "1_0", "-1", "0", "NaN", "Infinity", "1e99999"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate(value, "1.8")
                with self.assertRaises(ValueError):
                    calculate("70", value)

    def test_cli_retries_invalid_field(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["abc", "-1", "72.25", "0", "170", "1.7"]):
            with redirect_stdout(output):
                bmi_cli.main()
        self.assertIn("Weight must be a number", output.getvalue())
        self.assertIn("Height must be", output.getvalue())
        self.assertIn("BMI: 25.00\nCategory: Overweight", output.getvalue())

    def test_date_validation(self):
        self.assertEqual(measurement_date(""), date.today())
        self.assertEqual(measurement_date("2024-02-29"), date(2024, 2, 29))
        for bad in ["2025-02-29", "12/12/2024", (date.today()+timedelta(days=1)).isoformat()]:
            with self.assertRaises(ValueError):
                measurement_date(bad)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        self.db = Database(self.path)
        self.db.initialize()
        self.user = self.db.add_profile("  O'Neil  ")
        self.result = calculate("70.5", "1.75")

    def test_profile_validation(self):
        self.assertEqual(self.user, "O'Neil")
        for bad in [" ", "o'neil", "a"*33, "a\nb"]:
            with self.assertRaises(ValueError):
                self.db.add_profile(bad)
        self.assertEqual(self.db.profiles(), [self.user])

    def test_profiles_persistence_order_and_deletion(self):
        second = self.db.add_profile("Sam")
        today = date.today()
        yesterday = today - timedelta(days=1)
        self.db.save(self.user, today, self.result)
        self.db.save(self.user, yesterday, calculate("72", "1.75"))
        self.db.save(self.user, today, calculate("73", "1.75"))
        reopened = Database(self.path)
        reopened.initialize()
        self.assertEqual(reopened.history(second), [])
        rows = reopened.history(self.user)
        self.assertEqual([r.day for r in rows], [yesterday, today, today])
        self.assertEqual(rows[1].measurement, self.result)
        reopened.delete(second, rows[0].id)
        self.assertEqual(len(reopened.history(self.user)), 3)
        reopened.delete(self.user, rows[0].id)
        self.assertEqual(len(reopened.history(self.user)), 2)

    def test_write_error_rolls_back(self):
        with self.assertRaises(StorageError):
            self.db.save("Unknown", date.today(), self.result)
        self.assertEqual(self.db.history(self.user), [])

    def test_corrupt_file_and_unavailable_directory(self):
        self.path.write_bytes(b"invalid database content")
        with self.assertRaises(StorageError):
            self.db.history(self.user)
        with self.assertRaises(StorageError):
            Database(self.path / "file.sqlite3").initialize()


if __name__ == "__main__":
    unittest.main()
