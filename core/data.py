"""Load the cleaned constituency dataset and validate it against the ECN totals.

Pure pandas/standard-library code (no Streamlit) so it can be unit tested.
The dataset is copied from the analytics project; it is never modified here.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from core import national_totals as nt

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "election_clean.csv"

DATASET_SOURCE = (
    "ECN HoR FPTP constituency results, cleaned dataset "
    "(election_clean.csv, 165 constituencies per election)."
)

# dataset column -> national-totals metric key
SUM_COLUMNS = {
    "registered_voters": "registered",
    "votes_cast": "cast",
    "valid_votes": "valid",
    "invalid_votes": "invalid",
}

VERIFIED = "VERIFIED"
UNVERIFIED = "UNVERIFIED"


def load_constituency_data(path: Path | str = DATA_PATH) -> pd.DataFrame:
    """Return the cleaned FPTP constituency table (one row per constituency)."""
    return pd.read_csv(path)


def yearly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Sum the vote columns per election year."""
    return df.groupby("year")[list(SUM_COLUMNS)].sum().sort_index()


def _reference(ballot_type: str, year: int) -> dict[str, int] | None:
    if ballot_type == "FPTP":
        return nt.FPTP_NATIONAL.get(year)
    if ballot_type == "PR":
        return nt.PR_NATIONAL.get(year)
    raise ValueError(f"Unknown ballot type: {ballot_type!r}")


def verify_national(df: pd.DataFrame, ballot_type: str = "FPTP") -> pd.DataFrame:
    """Compare the dataset's national sums with the authoritative ECN figures.

    Returns one row per year with the status (VERIFIED / UNVERIFIED) and the
    signed difference for each metric. A non-zero difference means the
    constituency data does NOT reconcile with the official national total.
    """
    subset = df[df["ballot_type"] == ballot_type]
    totals = yearly_totals(subset)
    rows: list[dict] = []
    for year, sums in totals.iterrows():
        year = int(year)
        reference = _reference(ballot_type, year)
        record: dict = {"year": year, "ballot_type": ballot_type}
        if reference is None:
            record["status"] = UNVERIFIED
            record["note"] = "No ECN national reference available for this year."
            rows.append(record)
            continue
        diffs = {
            f"diff_{metric}": int(sums[column]) - reference[metric]
            for column, metric in SUM_COLUMNS.items()
        }
        record.update(diffs)
        record["status"] = VERIFIED if all(v == 0 for v in diffs.values()) else UNVERIFIED
        rows.append(record)
    return pd.DataFrame(rows)


def verified_years(df: pd.DataFrame, ballot_type: str = "FPTP") -> list[int]:
    report = verify_national(df, ballot_type)
    return sorted(int(y) for y in report.loc[report["status"] == VERIFIED, "year"])


def unverified_years(df: pd.DataFrame, ballot_type: str = "FPTP") -> list[int]:
    report = verify_national(df, ballot_type)
    return sorted(int(y) for y in report.loc[report["status"] == UNVERIFIED, "year"])
