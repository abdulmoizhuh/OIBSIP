"""Tests for password generation and the terminal interface."""

import io
import itertools
import unittest
from unittest.mock import patch

import cli
from generator import (
    AMBIGUOUS,
    CHARACTER_TYPES,
    MAX_LENGTH,
    generate_password,
    parse_length,
    password_strength,
)


class GeneratorTests(unittest.TestCase):
    def test_all_valid_combinations(self):
        for count in range(2, 5):
            for selected in itertools.combinations(CHARACTER_TYPES, count):
                for exclude in (True, False):
                    for length in (8, 16, 65):
                        with self.subTest(types=selected, exclude=exclude, length=length):
                            password = generate_password(length, selected, exclude)
                            self.assertEqual(len(password), length)
                            for name, chars in CHARACTER_TYPES.items():
                                present = bool(set(chars).intersection(password))
                                self.assertEqual(present, name in selected)
                            if exclude:
                                self.assertFalse(set("0O1lI").intersection(password))

    def test_retry_if_a_required_class_is_missing(self):
        with patch("generator.secrets.choice", side_effect="aaaaaaaa7bcdabcd") as choice:
            password = generate_password(8, ["Lowercase", "Numbers"], True)
        self.assertEqual(password, "7bcdabcd")
        self.assertEqual(choice.call_count, 16)
        alphabet = choice.call_args.args[0]
        self.assertFalse(set(AMBIGUOUS).intersection(alphabet))

    def test_invalid_character_choices(self):
        for types in ([], ["Numbers"], ["Symbols", "Symbols"], ["Uppercase", "Other"]):
            with self.subTest(types=types), self.assertRaises(ValueError):
                generate_password(16, types)

    def test_invalid_length(self):
        for value in (None, -8, 0, 7, 8.5, 12.0, "16", True, MAX_LENGTH + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                generate_password(value, CHARACTER_TYPES)
        for text in ("", "   ", "abc", "9.0", "2_0", "-10", "7", "9" * 5000):
            with self.subTest(text=text[:10]), self.assertRaises(ValueError):
                parse_length(text)

    def test_length_bounds(self):
        self.assertEqual(parse_length(" 8 "), 8)
        self.assertEqual(parse_length(str(MAX_LENGTH)), MAX_LENGTH)
        self.assertEqual(len(generate_password(MAX_LENGTH, CHARACTER_TYPES)), MAX_LENGTH)

    def test_strength_reflects_length_and_diversity(self):
        for password, expected in [
            ("Ab1!" * 2, "Weak"),
            ("Ab1!" * 3, "Medium"),
            ("Ab" * 8, "Medium"),
            ("Ab1!" * 4, "Strong"),
            ("Ab" * 10, "Strong"),
        ]:
            with self.subTest(password=password):
                self.assertEqual(password_strength(password), expected)


class CliTests(unittest.TestCase):
    def test_validation_and_repeat(self):
        answers = [
            "nope", "7", "12", "maybe", "n", "n", "n", "n",
            "y", "n", "n", "n", "yes", "yes", "no", "no", "y", "y",
            "8", "n", "n", "y", "y", "n", "n",
        ]
        with patch("builtins.input", side_effect=answers), patch("sys.stdout", new=io.StringIO()) as output:
            cli.main()
        log = output.getvalue()
        self.assertEqual(log.count("whole number"), 2)
        self.assertEqual(log.count("at least two"), 2)
        self.assertIn("Please enter y or n", log)
        passwords = [line[10:] for line in log.splitlines() if line.startswith("Password: ")]
        self.assertEqual([len(p) for p in passwords], [12, 8])
        self.assertTrue(passwords[0].isalpha())
        self.assertFalse(set(AMBIGUOUS).intersection(passwords[0]))
        self.assertFalse(any(c.isalpha() for c in passwords[1]))

    def test_exit_on_closed_input(self):
        with patch("builtins.input", side_effect=EOFError), patch("sys.stdout", new=io.StringIO()):
            cli.main()


if __name__ == "__main__":
    unittest.main()
