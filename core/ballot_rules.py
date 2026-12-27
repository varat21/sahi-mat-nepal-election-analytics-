"""Ballot validity rules for the practice ballot (simplified FPTP model).

Ported unchanged from the Sahi Mat app's ``checker.py`` so the practice logic
lives in its own module with unit tests (tests/test_ballot_rules.py).

The five practice rules
-----------------------
1. No stamp                          -> invalid ("blank")
2. A mark that is not the official stamp (e.g. a thumbprint) -> invalid ("wrong_mark")
3. The stamp touches two or more boxes            -> invalid ("on_line")
4. Stamps placed in two or more boxes             -> invalid ("two_symbols")
5. The stamp sits inside exactly one box          -> valid   ("valid")

Documented simplification: a stamp whose centre is slightly outside a box but
whose round edge still overlaps it counts as touching that box. Confirm against
the Election Commission directive before using this for real voter education.
"""

from __future__ import annotations

BOX = 180          # size of one symbol box, in pixels
MARGIN = 30        # white border around the ballot
RADIUS = 24        # radius of the stamp
SIZE = MARGIN * 2 + BOX * 2

# (left, top, right, bottom) of the four boxes: क, ख, ग, घ
BOXES = [(MARGIN + c * BOX, MARGIN + r * BOX,
          MARGIN + (c + 1) * BOX, MARGIN + (r + 1) * BOX)
         for r in range(2) for c in range(2)]

STAMP = "stamp"
THUMB = "thumb"

VALID = "valid"
BLANK = "blank"
WRONG_MARK = "wrong_mark"
OUTSIDE = "outside"
ON_LINE = "on_line"
TWO_SYMBOLS = "two_symbols"

RESULT_CODES = (VALID, BLANK, WRONG_MARK, OUTSIDE, ON_LINE, TWO_SYMBOLS)
MISTAKE_CODES = (BLANK, WRONG_MARK, OUTSIDE, ON_LINE, TWO_SYMBOLS)

# Short English labels (used by the practice-results page and charts).
RESULT_LABELS = {
    VALID: "Valid vote",
    BLANK: "Not stamped at all",
    WRONG_MARK: "Not the official stamp",
    OUTSIDE: "Stamp outside the boxes",
    ON_LINE: "Stamp touching two boxes",
    TWO_SYMBOLS: "Stamped two or more boxes",
}

# Nepali + English feedback shown after the user presses Check.
MESSAGES = {
    VALID: "सदर मत। तपाईंको मत गनिन्छ। (Valid vote)",
    BLANK: "बदर मत। कुनै छाप लगाइएको छैन। (No stamp)",
    WRONG_MARK: "बदर मत। मतदान छाप मात्र प्रयोग गर्नुहोस्। "
                "(Not the official stamp)",
    OUTSIDE: "बदर मत। छाप कोठाभित्र लगाउनुहोस्। (Stamp is outside the boxes)",
    ON_LINE: "बदर मत। छाप एउटै कोठाभित्र हुनुपर्छ। (Stamp touches two boxes)",
    TWO_SYMBOLS: "बदर मत। एउटा चिन्हमा मात्र छाप लगाउनुहोस्। (Two symbols stamped)",
}


def touched_boxes(x: float, y: float, radius: int = RADIUS) -> list[int]:
    """Return the numbers of the boxes that a round stamp touches."""
    hits = []
    for number, (left, top, right, bottom) in enumerate(BOXES):
        # nearest point of the box to the centre of the stamp
        nx = min(max(x, left), right)
        ny = min(max(y, top), bottom)
        if (x - nx) ** 2 + (y - ny) ** 2 < radius ** 2:
            hits.append(number)
    return hits


def check(marks) -> str:
    """Return the validity code for a ballot.

    ``marks`` is a list of ``(x, y, kind)`` tuples; ``kind`` is ``"stamp"`` for
    the official stamp or any other string (e.g. ``"thumb"``) for a wrong mark.
    """
    if not marks:
        return BLANK
    if any(kind != STAMP for _, _, kind in marks):
        return WRONG_MARK
    chosen = set()
    for x, y, _ in marks:
        hits = touched_boxes(x, y)
        if not hits:
            return OUTSIDE
        if len(hits) > 1:
            return ON_LINE
        chosen.add(hits[0])
    if len(chosen) > 1:
        return TWO_SYMBOLS
    return VALID


def is_valid(code: str) -> bool:
    return code == VALID


def explain(code: str) -> str:
    return MESSAGES.get(code, code)
