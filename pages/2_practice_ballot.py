"""Page 2 — Practice ballot.

Invented symbols only. The user picks a mark, stamps a box, checks the ballot
and sees whether it counts, with the stamped box highlighted and the reason
explained. Anonymous: only session id, attempt, mistake type, time and an
optional district are saved (see core/practice_db.py).
"""

from __future__ import annotations

import time

import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from core import ballot_rules as br
from core import data as dm
from core import practice_db as db
from core.ballot_image import SYMBOL_LABELS, SYMBOL_NAMES_EN, draw_ballot
from core.ballot_rules import BOXES
from core.theme import COLORS

BALLOT_ALT = (
    "Practice ballot: four invented symbols in a two-by-two grid. "
    "Your stamps are drawn on top, and the box a mark landed in is highlighted "
    "after you check the vote."
)


@st.cache_data
def _districts():
    return sorted(dm.load_constituency_data()["district_standard"].unique())


def new_ballot() -> None:
    state = st.session_state
    state.marks = []
    state.result = None
    state.seconds = None
    state.started = time.time()
    state.ballot_id = state.get("ballot_id", 0) + 1
    state.last_click = None


def add_mark(box_index: int, kind: str) -> None:
    left, top, right, bottom = BOXES[box_index]
    cx, cy = (left + right) // 2, (top + bottom) // 2
    st.session_state.marks.append((cx, cy, kind))


def touched_boxes(marks) -> list[int]:
    """Box indices that any mark touches, in order."""
    hit: set[int] = set()
    for x, y, _ in marks:
        hit.update(br.touched_boxes(x, y))
    return sorted(hit)


def box_name(index: int) -> str:
    return f"{SYMBOL_LABELS[index]} ({SYMBOL_NAMES_EN[index]})"


@st.fragment(run_every="1s")
def _timer() -> None:
    """A small self-refreshing clock so the user can see time on the ballot."""
    session = st.session_state
    if session.result is None:
        elapsed = time.time() - session.started
        st.metric("Time on this ballot", f"{elapsed:0.0f}s", border=True,
                  help="Running clock for the ballot you are stamping now.")
    else:
        st.metric("Time on this ballot", f"{session.seconds:0.0f}s", border=True,
                  help="Time taken for the last checked ballot.")


state = st.session_state
if "session" not in state:
    state.session = db.new_session_id()   # random, never linked to a person
    state.attempt = 0
    state.history = []
    new_ballot()

# --- header ---------------------------------------------------------------
left, right = st.columns([3, 1], vertical_alignment="center")
with left:
    st.title("Practice ballot", icon=":material/how_to_vote:", anchor=False)
    st.caption(
        "Practise with invented symbols. This is not real voting and your "
        "choice is never saved."
    )
with right:
    if st.button("Back to dashboard", icon=":material/arrow_back:",
                 width="stretch", key="back"):
        st.switch_page("pages/1_dashboard.py")

st.info(
    "**How to practise**  \n"
    "1. Choose the official **voting stamp** (or a thumbprint to practise a "
    "wrong mark).  \n"
    "2. Stamp inside **exactly one** box.  \n"
    "3. Press **Check my vote** to see whether the ballot counts.",
    icon=":material/info:",
)

# --- session strip --------------------------------------------------------
valid_count = sum(1 for code in state.history if br.is_valid(code))
invalid_count = len(state.history) - valid_count

strip = st.columns([1, 1, 1, 1.4])
strip[0].metric("Attempts", f"{state.attempt}", border=True,
                help="Ballots checked in this session.")
strip[1].metric("Valid", f"{valid_count}", border=True,
                help="Ballots counted as valid so far.")
strip[2].metric("Invalid", f"{invalid_count}", border=True,
                help="Ballots rejected so far.")
with strip[3]:
    _timer()

# --- ballot + controls ----------------------------------------------------
ballot_col, control_col = st.columns([1, 1], gap="large")

with ballot_col:
    st.subheader("Your ballot", anchor=False, icon=":material/ballot:")
    stamped = touched_boxes(state.marks)
    if state.result:
        highlight_color = (COLORS["valid"] if br.is_valid(state.result)
                           else COLORS["invalid"])
        image = draw_ballot(state.marks, highlight_boxes=stamped,
                            highlight_color=highlight_color)
    else:
        image = draw_ballot(state.marks)
    st.image(
        image,
        width=420,
        alt=BALLOT_ALT,
        caption="Invented symbols only — not real party logos.",
    )

with control_col:
    st.subheader("Stamp the ballot", anchor=False, icon=":material/touch_app:")
    st.caption("Choose a mark type, then press a symbol to stamp that box.")

    kind_label = st.segmented_control(
        "Mark type",
        ["Voting stamp", "Thumbprint (wrong mark)"],
        default="Voting stamp",
        key="kind",
        help="The official voting stamp is valid; a thumbprint is a wrong mark.",
    ) or "Voting stamp"
    kind = br.STAMP if kind_label == "Voting stamp" else br.THUMB

    locked = state.result is not None
    row1 = st.columns(2, gap="small")
    row2 = st.columns(2, gap="small")
    for col, i in [(row1[0], 0), (row1[1], 1), (row2[0], 2), (row2[1], 3)]:
        with col:
            if st.button(f"{SYMBOL_LABELS[i]} ({SYMBOL_NAMES_EN[i]})",
                         key=f"sym{i}", width="stretch", disabled=locked,
                         help=f"Stamp the {SYMBOL_NAMES_EN[i]} box."):
                add_mark(i, kind)
                st.rerun()

    undo_col, clear_col = st.columns(2, gap="small")
    with undo_col:
        if st.button("Undo", icon=":material/undo:",
                     disabled=locked or not state.marks,
                     key="undo", width="stretch"):
            state.marks.pop()
            st.rerun()
    with clear_col:
        if st.button("Clear all", icon=":material/backspace:",
                     disabled=locked or not state.marks,
                     key="clear", width="stretch"):
            state.marks = []
            st.rerun()

    st.caption(f"Stamps on this ballot: **{len(state.marks)}**")

    with st.expander("Advanced: stamp anywhere (edge and on-the-line marks)",
                     icon=":material/ads_click:"):
        st.caption("Tap anywhere on the ballot to mark that exact point.")
        click = streamlit_image_coordinates(draw_ballot(state.marks),
                                            key=f"ballot_{state.ballot_id}")
        if click and not locked:
            scale = br.SIZE / click.get("width", br.SIZE)
            point = (click["x"], click["y"], click.get("unix_time"))
            if point != state.last_click:
                state.last_click = point
                state.marks.append((click["x"] * scale, click["y"] * scale, kind))
                st.rerun()

st.divider()

# --- actions --------------------------------------------------------------
with st.expander("Optional: district for anonymous grouping",
                 icon=":material/location_on:"):
    districts = _districts()
    district = st.selectbox(
        "District",
        ["Prefer not to say"] + districts,
        help="Used only to group anonymous practice results by area.",
    )
district_value = None if district == "Prefer not to say" else district

act1, act2 = st.columns(2)
with act1:
    if st.button("Check my vote", icon=":material/fact_check:", type="primary",
                 width="stretch", disabled=state.result is not None, key="check"):
        state.seconds = time.time() - state.started
        state.result = br.check(state.marks)
        state.attempt += 1
        state.history.append(state.result)
        db.save_attempt(
            state.session, state.attempt, state.result,
            state.seconds,
            district=district_value,
        )
        st.rerun()
with act2:
    if st.button("Try again", icon=":material/refresh:", width="stretch",
                 key="try_again"):
        new_ballot()
        st.rerun()

if state.result:
    stamped = touched_boxes(state.marks)
    if br.is_valid(state.result):
        st.success(br.MESSAGES[state.result], title="Valid vote — it is counted",
                   icon=":material/check_circle:")
    else:
        st.error(br.MESSAGES[state.result],
                 title=f"Invalid — {br.RESULT_LABELS[state.result]}",
                 icon=":material/cancel:")
    detail = (f"Mark landed in: {', '.join(box_name(b) for b in stamped)}."
              if stamped else "No box was marked.")
    st.caption(f"{detail} Attempt #{state.attempt} saved anonymously.")

with st.expander("The five practice rules (FPTP)", icon=":material/rule:"):
    st.markdown(
        "- No stamp → **invalid**\n"
        "- Not the official stamp → **invalid**\n"
        "- Stamp touching two or more boxes → **invalid**\n"
        "- Stamps in two or more boxes → **invalid**\n"
        "- Stamp only inside one box → **valid**\n\n"
        "These practice rules still need to be checked against the Election "
        "Commission directive."
    )
