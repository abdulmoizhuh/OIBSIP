"""Password rules shared by the desktop and command-line applications."""

import secrets
import string
from collections.abc import Iterable

MIN_LENGTH = 8
MAX_LENGTH = 4096
DEFAULT_LENGTH = 16
AMBIGUOUS = "0O1lI"
CHARACTER_TYPES = {
    "Uppercase": string.ascii_uppercase,
    "Lowercase": string.ascii_lowercase,
    "Numbers": string.digits,
    "Symbols": string.punctuation,
}


def parse_length(text: str) -> int:
    """Accept whole decimal numbers only, including when typed in a spinbox."""
    text = text.strip()
    if text.isdecimal() and len(text) <= len(str(MAX_LENGTH)):
        length = int(text)
        if MIN_LENGTH <= length <= MAX_LENGTH:
            return length
    raise ValueError(f"Enter a whole number from {MIN_LENGTH} to {MAX_LENGTH}.")


def generate_password(
    length: int, types: Iterable[str], exclude_ambiguous: bool = False
) -> str:
    """Sample uniformly from the passwords satisfying all selected rules."""
    if type(length) is not int or not MIN_LENGTH <= length <= MAX_LENGTH:
        raise ValueError(f"Length must be an integer from {MIN_LENGTH} to {MAX_LENGTH}.")

    selected = set(types)
    if selected.difference(CHARACTER_TYPES):
        raise ValueError("Unknown character type.")
    if len(selected) < 2:
        raise ValueError("Choose at least two character types.")

    excluded = AMBIGUOUS if exclude_ambiguous else ""
    groups = [
        "".join(c for c in characters if c not in excluded)
        for name, characters in CHARACTER_TYPES.items()
        if name in selected
    ]
    alphabet = "".join(groups)
    # Discard incomplete draws so that required characters have no fixed positions.
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(c in group for c in password) for group in groups):
            return password


def password_strength(password: str) -> str:
    """A simple length and diversity rating for generated passwords."""
    diversity = sum(
        any(c in group for c in password) for group in CHARACTER_TYPES.values()
    )
    if len(password) < 12 or diversity < 2:
        return "Weak"
    if len(password) >= 20 or (len(password) >= 16 and diversity >= 3):
        return "Strong"
    return "Medium"
