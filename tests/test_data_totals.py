"""Validate the dataset against the authoritative ECN national totals.

Run:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import data, national_totals as nt  # noqa: E402

DF = data.load_constituency_data()


class DatasetShapeTests(unittest.TestCase):
    def test_all_rows_are_fptp(self):
        self.assertEqual(set(DF["ballot_type"].unique()), {"FPTP"})

    def test_one_row_per_constituency(self):
        for year, group in DF.groupby("year"):
            with self.subTest(year=year):
                self.assertEqual(len(group), 165)
                self.assertTrue(group["constituency_id"].is_unique)

    def test_coverage(self):
        self.assertEqual(sorted(DF["year"].unique()), [2079, 2082])


class NationalTotalsTests(unittest.TestCase):
    def test_2079_matches_ecn_fptp_totals(self):
        report = data.verify_national(DF, "FPTP").set_index("year")
        row = report.loc[2079]
        self.assertEqual(row["status"], data.VERIFIED)
        for metric in nt.METRIC_KEYS:
            self.assertEqual(row[f"diff_{metric}"], 0)

    def test_2082_is_flagged_unverified(self):
        """Cleaned 2082 rows do NOT reconcile with the ECN FPTP national total."""
        report = data.verify_national(DF, "FPTP").set_index("year")
        row = report.loc[2082]
        self.assertEqual(row["status"], data.UNVERIFIED)
        self.assertEqual(row["diff_registered"], 0)
        self.assertEqual(row["diff_cast"], 11_280_817 - 11_168_032)  # +112_785
        self.assertEqual(row["diff_valid"], 10_835_025 - 10_559_017)  # +275_008
        self.assertEqual(row["diff_invalid"], 445_792 - 609_015)  # -163_223
        self.assertEqual(data.verified_years(DF), [2079])
        self.assertEqual(data.unverified_years(DF), [2082])

    def test_fptp_and_pr_are_not_the_same_ballot(self):
        fptp = nt.FPTP_NATIONAL[2082]
        pr = nt.PR_NATIONAL[2082]
        self.assertNotEqual(fptp["cast"], pr["cast"])
        self.assertNotEqual(fptp["invalid"], pr["invalid"])
        self.assertNotIn("PR", set(DF["ballot_type"].unique()))


if __name__ == "__main__":
    unittest.main()
