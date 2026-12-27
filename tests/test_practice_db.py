"""Tests for the anonymous practice log, including privacy guarantees.

Run:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import practice_db as db  # noqa: E402


class PracticeLogTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "test_practice.db"

    def tearDown(self):
        self._tmp.cleanup()

    def test_schema_has_only_allowed_columns(self):
        expected = {"id", "session", "attempt", "mistake_type", "seconds", "district", "created"}
        self.assertEqual(set(db.columns(self.path)), expected)

    def test_no_forbidden_personal_columns_exist(self):
        stored = {c.lower() for c in db.columns(self.path)}
        self.assertEqual(stored & db.FORBIDDEN_FIELDS, set())

    def test_roundtrip(self):
        session = db.new_session_id()
        db.save_attempt(session, 1, "blank", 4.27, district="Kathmandu", path=self.path)
        db.save_attempt(session, 2, "valid", 3.1, path=self.path)
        df = db.load_attempts(self.path)
        self.assertEqual(len(df), 2)
        self.assertEqual(list(df["attempt"]), [1, 2])
        self.assertEqual(list(df["mistake_type"]), ["blank", "valid"])
        self.assertEqual(df.loc[0, "district"], "Kathmandu")
        self.assertTrue(pd.isna(df.loc[1, "district"]))
        self.assertEqual(df.loc[0, "seconds"], 4.3)  # rounded to 1 dp

    def test_session_ids_are_anonymous_and_unique(self):
        a, b = db.new_session_id(), db.new_session_id()
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 12)

    def test_clear(self):
        db.save_attempt("s", 1, "valid", 1.0, path=self.path)
        db.clear_attempts(self.path)
        self.assertTrue(db.load_attempts(self.path).empty)


if __name__ == "__main__":
    unittest.main()
