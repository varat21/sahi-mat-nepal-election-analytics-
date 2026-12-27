"""Page 3 — Practice results (PRACTICE DATA, separate from official results).

Common mistakes, first-versus-later attempts and a per-district breakdown from
the anonymous practice log.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core import ballot_rules as br
from core import practice_db as db
from core.theme import COLORS, practice_banner, source, style_fig

PRACTICE_SOURCE = "practice.db — the anonymous practice log of this app (not official results)."


@st.dialog("Clear practice data")
def _clear_dialog() -> None:
    """Ask for confirmation before deleting the anonymous practice log."""
    st.warning(
        "This permanently deletes every anonymous practice attempt stored on "
        "this device. It cannot be undone.",
        icon=":material/warning:",
    )
    if st.button("Delete all practice data", type="primary",
                 icon=":material/delete_forever:"):
        db.clear_attempts()
        st.rerun()


st.title("Practice results", icon=":material/insights:", anchor=False)
practice_banner()
st.caption(
    "How people performed on the practice ballot. This is practice data only "
    "and must not be compared with official invalid-vote figures."
)

df = db.load_attempts()

if df.empty:
    st.info(
        "No practice data yet. Fill in a ballot on the Practice ballot page first.",
        icon=":material/info:",
    )
    if st.button("Go to Practice ballot", icon=":material/how_to_vote:"):
        st.switch_page("pages/2_practice_ballot.py")
    st.stop()

total = len(df)
sessions = df["session"].nunique()
error_rate = (df["mistake_type"] != br.VALID).mean() * 100
median_seconds = df["seconds"].median()
first_attempts = df[df["attempt"] == 1]
first_error = (
    (first_attempts["mistake_type"] != br.VALID).mean() * 100
    if not first_attempts.empty else float("nan")
)

k = st.columns(4)
k[0].metric("Total attempts", f"{total:,}", border=True,
            help="Ballots checked on the practice page.")
k[1].metric("Sessions", f"{sessions:,}", border=True,
            help="Distinct anonymous practice sessions.")
k[2].metric("Overall error rate", f"{error_rate:.0f}%", border=True,
            help="Share of attempts that were invalid, across all attempts.")
k[3].metric("Districts recorded", f"{df['district'].dropna().nunique():,}",
            border=True, help="Districts given (optional) while practising.")

k2 = st.columns(4)
k2[0].metric("First-attempt error rate",
             f"{first_error:.0f}%" if first_error == first_error else "—",
             border=True,
             help="Share of first attempts that were invalid.")
k2[1].metric("Median time per attempt", f"{median_seconds:.1f}s", border=True,
             help="Median seconds spent on a ballot before checking it.")
k2[2].metric("Valid attempts",
             f"{int((df['mistake_type'] == br.VALID).sum()):,}", border=True,
             help="Attempts counted as valid.")
k2[3].metric("Invalid attempts",
             f"{int((df['mistake_type'] != br.VALID).sum()):,}", border=True,
             help="Attempts rejected as invalid.")

st.divider()

# --- insights -------------------------------------------------------------
mistakes = df[df["mistake_type"] != br.VALID]
insights: list[str] = []
if not mistakes.empty:
    top = mistakes["mistake_type"].value_counts()
    insights.append(
        f"Most common mistake: **{br.RESULT_LABELS.get(top.index[0], top.index[0])}** "
        f"({top.iloc[0]:,} of {len(mistakes):,} invalid attempts)."
    )
repeaters_check = df[df["attempt"] > 1]
if not first_attempts.empty and not repeaters_check.empty:
    later_error = (repeaters_check["mistake_type"] != br.VALID).mean() * 100
    direction = "improved" if later_error < first_error else "did not improve"
    insights.append(
        f"Repeat attempts **{direction}**: first-attempt error "
        f"{first_error:.0f}% vs later-attempt error {later_error:.0f}%."
    )
if insights:
    with st.card("Key insights", icon=":material/lightbulb:",
                 caption="Computed from the anonymous practice log"):
        for line in insights:
            st.markdown(f"- {line}")

# --- common mistakes ------------------------------------------------------
with st.card("Common mistakes", icon=":material/report:",
             caption="Invalid results by reason"):
    if mistakes.empty:
        st.info("No mistakes recorded yet.", icon=":material/check_circle:")
    else:
        counts = (mistakes["mistake_type"].value_counts()
                  .rename_axis("mistake_type").reset_index(name="count"))
        counts["label"] = counts["mistake_type"].map(br.RESULT_LABELS)
        counts["share"] = counts["count"] / counts["count"].sum() * 100
        fig = px.bar(counts, x="count", y="label", orientation="h", text_auto=True)
        fig.update_traces(marker_color=COLORS["bar"], textposition="outside")
        fig.update_yaxes(title="", autorange="reversed")
        fig.update_xaxes(title="Attempts")
        st.plotly_chart(
            style_fig(fig, height=340),
            width="stretch",
            alt="Horizontal bar chart of invalid practice attempts grouped by the reason they were rejected.",
        )
        source(PRACTICE_SOURCE)

# --- first vs later attempts ---------------------------------------------
with st.card("First versus later attempts", icon=":material/trending_up:"):
    first = df[df["attempt"] == 1].set_index("session")["mistake_type"]
    later = df[df["attempt"] > 1].set_index("session")["mistake_type"]
    repeaters = first.index.intersection(later.index)

    if len(repeaters):
        cmp = [
            {"group": "First attempt", "error_rate": (first[repeaters] != br.VALID).mean() * 100},
            {"group": "Later attempts", "error_rate": (later[repeaters] != br.VALID).mean() * 100},
        ]
        fig = px.bar(cmp, x="group", y="error_rate", text_auto=".0f")
        fig.update_traces(marker_color=COLORS["bar"], textposition="outside")
        fig.update_yaxes(title="% invalid", range=[0, 100])
        fig.update_xaxes(title="")
        st.plotly_chart(
            style_fig(fig, height=300),
            width="stretch",
            alt="Bar chart comparing the invalid rate on a person's first attempt with their later attempts.",
        )
        source(f"{PRACTICE_SOURCE} Based on {len(repeaters)} sessions with 2+ attempts.")
    else:
        st.info("Not enough repeat sessions yet to compare first and later attempts.",
                icon=":material/info:")

# error rate by attempt number
with st.card("Error rate by attempt number", icon=":material/steps:"):
    by_attempt = df.copy()
    by_attempt["bucket"] = by_attempt["attempt"].clip(upper=4).astype(str).replace({"4": "4+"})
    order = ["1", "2", "3", "4+"]
    agg = (by_attempt.groupby("bucket")
           .apply(lambda x: (x["mistake_type"] != br.VALID).mean() * 100,
                  include_groups=False)
           .reindex(order).dropna().reset_index(name="error_rate"))
    agg["bucket"] = agg["bucket"].astype(str)
    fig = px.bar(agg, x="bucket", y="error_rate", text_auto=".0f")
    fig.update_traces(marker_color=COLORS["bar_soft"], textposition="outside")
    fig.update_yaxes(title="% invalid", range=[0, 100])
    fig.update_xaxes(title="Attempt number")
    st.plotly_chart(
        style_fig(fig, height=280),
        width="stretch",
        alt="Bar chart of the invalid rate for the first, second, third and fourth-or-later attempts.",
    )
    source(PRACTICE_SOURCE)

# --- per-district breakdown ----------------------------------------------
with_district = df.dropna(subset=["district"])
if not with_district.empty:
    with st.card("Breakdown by district", icon=":material/location_on:",
                 caption="Only attempts where a district was given"):
        dtable = (
            with_district.groupby("district")
            .apply(
                lambda x: pd.Series(
                    {
                        "attempts": len(x),
                        "sessions": x["session"].nunique(),
                        "error_rate": (x["mistake_type"] != br.VALID).mean() * 100,
                        "median_seconds": x["seconds"].median(),
                    }
                ),
                include_groups=False,
            )
            .reset_index()
            .sort_values("error_rate", ascending=False)
        )
        st.dataframe(
            dtable,
            hide_index=True,
            alt="Table of practice activity per district: attempts, sessions, invalid rate and median time.",
            column_config={
                "district": "District",
                "attempts": st.column_config.NumberColumn("Attempts", format="%d"),
                "sessions": st.column_config.NumberColumn("Sessions", format="%d"),
                "error_rate": st.column_config.NumberColumn("Invalid rate", format="%.0f%%"),
                "median_seconds": st.column_config.NumberColumn("Median time", format="%.1fs"),
            },
        )
        source(PRACTICE_SOURCE)

# --- raw log + data management -------------------------------------------
with st.expander("Anonymous practice log (raw)", icon=":material/table_view:"):
    st.dataframe(
        df.drop(columns=["id"]),
        hide_index=True,
        alt="Raw anonymous practice log: session id, attempt, mistake type, seconds and district.",
    )
    st.download_button(
        "Download practice log",
        df.to_csv(index=False).encode("utf-8-sig"),
        "practice_log.csv",
        "text/csv",
        icon=":material/download:",
    )
    st.caption(
        "Columns: session id, attempt, mistake type, seconds, district. No name, "
        "voter id, phone number or chosen symbol is stored."
    )

st.divider()
st.caption("Data management")
if st.button("Clear practice data", icon=":material/delete_outline:", key="clear_data"):
    _clear_dialog()
