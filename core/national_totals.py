"""Authoritative national totals for Nepal House of Representatives elections.

These figures come from the project owner (Election Commission of Nepal, ECN
national summary). They are used ONLY to validate the constituency dataset.
Nothing here is invented or interpolated.

FPTP (first-past-the-post) and PR (proportional representation) are DIFFERENT
ballots. They must never be compared with each other, and constituency-level
rows only ever exist for FPTP.
"""

from __future__ import annotations

# First-past-the-post national totals.
# registered / cast / valid / invalid
FPTP_NATIONAL: dict[int, dict[str, int]] = {
    2079: {"registered": 17_988_570, "cast": 11_047_034, "valid": 10_487_958, "invalid": 559_076},
    2082: {"registered": 18_903_689, "cast": 11_168_032, "valid": 10_559_017, "invalid": 609_015},
}

# Proportional-representation national totals (separate ballot, no constituencies).
# 2082 PR: registered / cast / valid / invalid
PR_NATIONAL: dict[int, dict[str, int]] = {
    2082: {"registered": 18_903_689, "cast": 11_280_617, "valid": 10_835_025, "invalid": 445_592},
}

METRIC_KEYS = ("registered", "cast", "valid", "invalid")

SOURCE_FPTP = (
    "Election Commission of Nepal (ECN) national summary, House of Representatives "
    "elections (FPTP)."
)
SOURCE_PR = (
    "Election Commission of Nepal (ECN) national summary, House of Representatives "
    "elections (proportional representation)."
)
