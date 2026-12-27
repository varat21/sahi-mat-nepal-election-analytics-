"""Anonymous practice log stored in SQLite.

Privacy by design: we save only an anonymous session id, the attempt number,
the mistake type, the time taken and an OPTIONAL district. We never save a
name, voter id, phone number, address or the symbol the user chose.

Ported from the Sahi Mat app's ``database.py`` and extended with the
``mistake_type`` and ``district`` columns.
"""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parents[1] / "practice.db"

# Fields we deliberately never store (checked by the privacy unit test).
FORBIDDEN_FIELDS = {"name", "full_name", "voter_id", "id_number", "phone",
                    "mobile", "address", "symbol", "chosen_symbol", "email"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session      TEXT    NOT NULL,
    attempt      INTEGER NOT NULL,
    mistake_type TEXT    NOT NULL,
    seconds      REAL    NOT NULL,
    district     TEXT,
    created      TEXT    DEFAULT CURRENT_TIMESTAMP
)
"""


def new_session_id() -> str:
    """A random, per-visit id that cannot be linked to a person."""
    return uuid.uuid4().hex[:12]


def _connect(path: Path | str) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.execute(SCHEMA)
    return con


def save_attempt(session: str, attempt: int, mistake_type: str, seconds: float,
                 district: str | None = None, path: Path | str = DB_PATH) -> None:
    with closing(_connect(path)) as con, con:
        con.execute(
            "INSERT INTO attempts (session, attempt, mistake_type, seconds, district) "
            "VALUES (?, ?, ?, ?, ?)",
            (session, attempt, mistake_type, round(float(seconds), 1), district),
        )


def load_attempts(path: Path | str = DB_PATH) -> pd.DataFrame:
    with closing(_connect(path)) as con:
        return pd.read_sql_query("SELECT * FROM attempts", con)


def columns(path: Path | str = DB_PATH) -> list[str]:
    with closing(_connect(path)) as con:
        return [row[1] for row in con.execute("PRAGMA table_info(attempts)")]


def clear_attempts(path: Path | str = DB_PATH) -> None:
    with closing(_connect(path)) as con, con:
        con.execute("DELETE FROM attempts")
