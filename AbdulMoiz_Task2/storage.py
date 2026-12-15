"""Local SQLite storage. Every operation commits or rolls back, then closes."""

import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from bmi import Measurement, calculate


class StorageError(Exception):
    """The database could not be opened, read or written."""


@dataclass(frozen=True)
class Record:
    id: int
    day: date
    measurement: Measurement


def measurement_date(text: str) -> date:
    if not text.strip():
        return date.today()
    try:
        day = date.fromisoformat(text.strip())
        if day.isoformat() != text.strip():
            raise ValueError
    except ValueError:
        raise ValueError("Enter a valid date in YYYY-MM-DD format.") from None
    if day > date.today():
        raise ValueError("The measurement date cannot be in the future.")
    return day


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        try:
            with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
                db.execute("PRAGMA foreign_keys = ON")
                yield db
        except (OSError, sqlite3.Error) as error:
            raise StorageError(str(error)) from error

    def initialize(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(str(error)) from error
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS profiles (
                    name TEXT PRIMARY KEY NOT NULL,
                    name_key TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS measurements (
                    id INTEGER PRIMARY KEY,
                    profile TEXT NOT NULL REFERENCES profiles(name),
                    day TEXT NOT NULL,
                    weight TEXT NOT NULL,
                    height TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS by_profile_date
                    ON measurements(profile, day);
            """)

    def profiles(self) -> list[str]:
        with self.connection() as db:
            return [row[0] for row in db.execute("SELECT name FROM profiles ORDER BY name_key")]

    def add_profile(self, name: str) -> str:
        name = name.strip()
        if not name or not name.isprintable() or len(name) > 32:
            raise ValueError("Enter a name with 1 to 32 printable characters.")
        with self.connection() as db:
            cursor = db.execute(
                "INSERT INTO profiles(name, name_key) VALUES (?, ?) ON CONFLICT(name_key) DO NOTHING",
                (name, name.casefold()),
            )
            if not cursor.rowcount:
                raise ValueError("This profile already exists. Select it from the profile list.")
        return name

    def save(self, profile: str, day: date, result: Measurement):
        # Decimal strings preserve the original precision at category boundaries.
        with self.connection() as db:
            db.execute(
                "INSERT INTO measurements(profile, day, weight, height) VALUES (?, ?, ?, ?)",
                (profile, day.isoformat(), str(result.weight), str(result.height)),
            )

    def history(self, profile: str) -> list[Record]:
        with self.connection() as db:
            rows = db.execute(
                "SELECT id, day, weight, height FROM measurements "
                "WHERE profile = ? ORDER BY day, id", (profile,)
            )
            try:
                return [Record(key, date.fromisoformat(day), calculate(kg, metres))
                        for key, day, kg, metres in rows]
            except (ValueError, TypeError, AttributeError) as error:
                raise StorageError("A saved measurement is invalid.") from error

    def delete(self, profile: str, record_id: int):
        with self.connection() as db:
            db.execute("DELETE FROM measurements WHERE profile = ? AND id = ?",
                       (profile, record_id))
