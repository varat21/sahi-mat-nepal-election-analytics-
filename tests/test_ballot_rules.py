"""Known-good cases for the practice ballot rules (>= 50 cases).

Run:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import ballot_rules as br  # noqa: E402

S, T = br.STAMP, br.THUMB

# Box centres (see core/ballot_rules.BOXES):
#   B0 = top-left, B1 = top-right, B2 = bottom-left, B3 = bottom-right
B0 = (120, 120)
B1 = (300, 120)
B2 = (120, 300)
B3 = (300, 300)

# (name, marks, expected result code)
CASES = [
    # --- no stamp ---------------------------------------------------------
    ("blank: no marks at all", [], br.BLANK),

    # --- wrong mark (anything that is not the official stamp) -------------
    ("wrong_mark: thumbprint in a box", [(B0[0], B0[1], T)], br.WRONG_MARK),
    ("wrong_mark: thumbprint in last box", [(B3[0], B3[1], T)], br.WRONG_MARK),
    ("wrong_mark: stamp plus thumbprint", [(*B0, S), (*B1, T)], br.WRONG_MARK),
    ("wrong_mark: thumbprint outside", [(2, 2, T)], br.WRONG_MARK),
    ("wrong_mark: pencil mark", [(*B0, "pencil")], br.WRONG_MARK),
    ("wrong_mark: thumbprint on the line", [(210, 210, T)], br.WRONG_MARK),

    # --- valid: single box, interior -------------------------------------
    ("valid: centre of box 0", [(*B0, S)], br.VALID),
    ("valid: centre of box 1", [(*B1, S)], br.VALID),
    ("valid: centre of box 2", [(*B2, S)], br.VALID),
    ("valid: centre of box 3", [(*B3, S)], br.VALID),
    ("valid: box 0 upper-left area", [(60, 60, S)], br.VALID),
    ("valid: box 0 lower-right area", [(180, 180, S)], br.VALID),
    ("valid: box 1 upper-left area", [(240, 60, S)], br.VALID),
    ("valid: box 3 far corner area", [(360, 360, S)], br.VALID),
    ("valid: box 0 exactly on radius boundary", [(186, 186, S)], br.VALID),
    ("valid: overlapping box 0 corner from outside", [(14, 14, S)], br.VALID),
    ("valid: overlapping box 0 edge from outside", [(7, 30, S)], br.VALID),

    # --- valid: several stamps, same box ---------------------------------
    ("valid: two stamps in box 0", [(*B0, S), (130, 130, S)], br.VALID),
    ("valid: duplicate stamp point", [(*B0, S), (*B0, S)], br.VALID),
    ("valid: three stamps in box 0", [(100, 100, S), (140, 140, S), (160, 160, S)], br.VALID),
    ("valid: two stamps in box 3", [(*B3, S), (320, 320, S)], br.VALID),

    # --- invalid: stamp touches two or more boxes (on the line) ----------
    ("on_line: centre of vertical divider", [(210, 120, S)], br.ON_LINE),
    ("on_line: centre of horizontal divider", [(120, 210, S)], br.ON_LINE),
    ("on_line: right vertical divider", [(300, 210, S)], br.ON_LINE),
    ("on_line: lower horizontal divider", [(210, 300, S)], br.ON_LINE),
    ("on_line: centre of the whole ballot", [(210, 210, S)], br.ON_LINE),
    ("on_line: just right of divider", [(196, 120, S)], br.ON_LINE),
    ("on_line: just below divider", [(120, 196, S)], br.ON_LINE),
    ("on_line: near inner corner (box 0 side)", [(188, 188, S)], br.ON_LINE),
    ("on_line: straddling inner corner", [(205, 205, S)], br.ON_LINE),
    ("on_line: near inner corner (box 3 side)", [(225, 225, S)], br.ON_LINE),
    ("on_line: upper divider", [(210, 60, S)], br.ON_LINE),
    ("on_line: left divider", [(60, 210, S)], br.ON_LINE),
    ("on_line: lower divider", [(210, 360, S)], br.ON_LINE),
    ("on_line: right divider", [(360, 210, S)], br.ON_LINE),
    ("on_line: box 0 touching box 2 only", [(186, 190, S)], br.ON_LINE),
    ("on_line: valid stamp then on-line stamp", [(*B0, S), (210, 120, S)], br.ON_LINE),
    ("on_line: valid stamp then corner stamp", [(*B0, S), (210, 210, S)], br.ON_LINE),

    # --- invalid: stamps in two or more boxes ----------------------------
    ("two_symbols: boxes 0 and 1", [(*B0, S), (*B1, S)], br.TWO_SYMBOLS),
    ("two_symbols: boxes 0 and 2", [(*B0, S), (*B2, S)], br.TWO_SYMBOLS),
    ("two_symbols: boxes 0 and 3", [(*B0, S), (*B3, S)], br.TWO_SYMBOLS),
    ("two_symbols: boxes 1 and 2", [(*B1, S), (*B2, S)], br.TWO_SYMBOLS),
    ("two_symbols: three boxes", [(*B0, S), (*B3, S), (*B1, S)], br.TWO_SYMBOLS),
    ("two_symbols: all four boxes", [(*B0, S), (*B1, S), (*B2, S), (*B3, S)], br.TWO_SYMBOLS),
    ("two_symbols: box 0 twice then box 3", [(*B0, S), (130, 130, S), (*B3, S)], br.TWO_SYMBOLS),
    ("two_symbols: duplicate box 0 then box 1", [(*B0, S), (*B0, S), (*B1, S)], br.TWO_SYMBOLS),

    # --- invalid: stamp outside every box --------------------------------
    ("outside: top-left corner", [(2, 2, S)], br.OUTSIDE),
    ("outside: bottom-right corner", [(418, 418, S)], br.OUTSIDE),
    ("outside: above the boxes", [(210, 2, S)], br.OUTSIDE),
    ("outside: left of the boxes", [(2, 210, S)], br.OUTSIDE),
    ("outside: below the boxes", [(210, 418, S)], br.OUTSIDE),
    ("outside: right of the boxes", [(418, 210, S)], br.OUTSIDE),
    ("outside: far away", [(1000, 1000, S)], br.OUTSIDE),
    ("outside: diagonal just past the radius", [(13, 13, S)], br.OUTSIDE),
    ("outside: edge just past the radius", [(6, 30, S)], br.OUTSIDE),
    ("outside: after a valid stamp", [(*B0, S), (2, 2, S)], br.OUTSIDE),
    ("outside: top-right off ballot", [(420, 0, S)], br.OUTSIDE),

    # --- extra boundary / mixed cases ------------------------------------
    ("valid: two stamps, both only box 0", [(*B0, S), (186, 186, S)], br.VALID),
    ("on_line: second stamp on inner corner", [(*B0, S), (188, 188, S)], br.ON_LINE),
    ("valid: stamp then overlapping corner of box 0", [(*B0, S), (14, 14, S)], br.VALID),
    ("outside: stamp then diagonal miss", [(*B0, S), (13, 13, S)], br.OUTSIDE),
    ("valid: box 3 mid area", [(240, 240, S)], br.VALID),
]


class BallotRuleTests(unittest.TestCase):
    def test_case_count_is_at_least_50(self):
        self.assertGreaterEqual(len(CASES), 50)

    def test_expected_codes_are_known(self):
        for name, _marks, expected in CASES:
            with self.subTest(case=name):
                self.assertIn(expected, br.RESULT_CODES)

    def test_known_cases(self):
        for name, marks, expected in CASES:
            with self.subTest(case=name):
                self.assertEqual(br.check(marks), expected)

    def test_only_valid_code_is_treated_as_valid(self):
        for name, marks, expected in CASES:
            with self.subTest(case=name):
                self.assertEqual(br.is_valid(br.check(marks)), expected == br.VALID)

    def test_touched_boxes_examples(self):
        self.assertEqual(br.touched_boxes(*B0), [0])
        self.assertEqual(br.touched_boxes(210, 210), [0, 1, 2, 3])
        self.assertEqual(br.touched_boxes(210, 120), [0, 1])
        self.assertEqual(br.touched_boxes(2, 2), [])


if __name__ == "__main__":
    unittest.main()
