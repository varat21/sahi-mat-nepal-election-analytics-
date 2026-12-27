"""Page 1 — Nepal election dashboard (FPTP): 2079 and 2082.

Shows invalid-vote rate, turnout and non-voters for both elections, plus
district analysis, turnout relationships and the machine-learning risk ranking.

2082 is shown with a caveat: its cleaned constituency rows do not reconcile with
the ECN FPTP national total, so 2082 figures are indicative. FPTP and PR are
different ballots and are never compared with each other.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from core import data as dm
from core import national_totals as nt
from core.theme import COLORS, source, style_fig

SUM_COLS = ["registered_voters", "votes_cast", "valid_votes", "invalid_votes"]

# The trained model and its result tables live in the analytics project.
ROOT = Path(__file__).resolve().parents[1]
ANALYTICS_ROOT = ROOT.parent / "Nepal_Invalid_Vote_Prediction"
TABLES_DIR = ANALYTICS_ROOT / "outputs" / "tables"
METADATA_PATH = ANALYTICS_ROOT / "models" / "model_metadata.json"

PREDICTION_YEAR = 2082
RISK_ORDER = ["Low", "Moderate", "High", "Very high"]
CHART_SOURCE = f"{dm.DATASET_SOURCE} Totals checked against {nt.SOURCE_FPTP}"


@st.cache_data
def _load() -> pd.DataFrame:
    return dm.load_constituency_data()


@st.cache_data(show_spinner=False)
def _load_table(name: str) -> pd.DataFrame | None:
    path = TABLES_DIR / name
    if not path.exists():
        return None
    return pd.read_csv(path, encoding="utf-8-sig")


@st.cache_data(show_spinner=False)
def _load_metadata() -> dict:
    if not METADATA_PATH.exists():
        return {}
    return json.loads(METADATA_PATH.read_text(encoding="utf-8"))


def _weighted(numerator: pd.Series, denominator: pd.Series) -> float:
    total = denominator.sum()
    return 0.0 if not total else float(numerator.sum() / total * 100)


def _indicative_detail(report: pd.DataFrame, years: list[int]) -> str:
    """Build the reconciliation note from the computed diffs (never hard-coded)."""
    parts: list[str] = []
    for year in years:
        reference = nt.FPTP_NATIONAL.get(year)
        if reference is None or f"diff_cast" not in report.columns:
            parts.append(f"{year}: no ECN national reference available.")
            continue
        row = report.loc[year]
        parts.append(
            f"{year}: ECN expects cast {reference['cast']:,} / invalid "
            f"{reference['invalid']:,}, but the dataset has cast "
            f"{reference['cast'] + int(row['diff_cast']):,} / invalid "
            f"{reference['invalid'] + int(row['diff_invalid']):,}."
        )
    return " ".join(parts)


df = _load()
report = dm.verify_national(df, "FPTP").set_index("year")
years_all = sorted(int(y) for y in df["year"].unique())
unverified = [int(y) for y in report.index[report["status"] == dm.UNVERIFIED]]

# --- header ---------------------------------------------------------------
head_left, head_right = st.columns([4, 1], vertical_alignment="center")
with head_left:
    st.title("Nepal election dashboard", icon=":material/bar_chart:", anchor=False)
    st.caption(
        "House of Representatives (FPTP) — invalid-vote rate, turnout and "
        "non-voters for 2079 and 2082, district analysis and ML risk ranking. "
        "FPTP and PR are different ballots and are never mixed."
    )
    with st.container(horizontal=True, gap="small"):
        for year in years_all:
            if year in unverified:
                st.badge(f"{year} indicative", icon=":material/warning:", color="orange")
            else:
                st.badge(f"{year} verified", icon=":material/verified:", color="green")
with head_right:
    if st.button(
        "Practise voting",
        type="primary",
        icon=":material/how_to_vote:",
        width="stretch",
        key="practise",
    ):
        st.switch_page("pages/2_practice_ballot.py")

# --- filters --------------------------------------------------------------
with st.sidebar:
    st.markdown("#### Filters")
    years = st.pills(
        "Election year (BS)",
        years_all,
        selection_mode="multi",
        default=years_all,
        key="f_years",
        help="Both elections share the same 165 FPTP constituencies.",
    ) or years_all

    all_districts = sorted(df["district_standard"].unique())
    chosen_districts = st.multiselect(
        "District",
        all_districts,
        default=all_districts,
        key="f_districts",
        placeholder="All districts",
    )
    if not chosen_districts:
        chosen_districts = all_districts

    all_constituencies = sorted(df["constituency_id"].unique())
    with st.expander("Constituency refinement", expanded=False):
        chosen = st.multiselect(
            "Constituency",
            all_constituencies,
            default=all_constituencies,
            key="f_constituencies",
            placeholder="All constituencies",
        )
    if not chosen:
        chosen = all_constituencies

selected = df[
    df["year"].isin(years)
    & df["district_standard"].isin(chosen_districts)
    & df["constituency_id"].isin(chosen)
]

if not selected.empty and unverified:
    st.warning(
        _indicative_detail(report, unverified)
        + " Treat these years as indicative until a corrected ECN source is supplied.",
        title="Some elections do not reconcile with the ECN total",
        icon=":material/warning:",
    )

if selected.empty:
    st.info("No data matches the current selection. Widen the filters in the sidebar.")
    st.stop()

# --- KPI row --------------------------------------------------------------
tot = selected[SUM_COLS].sum()
turnout = _weighted(selected["votes_cast"], selected["registered_voters"])
invalid_rate = _weighted(selected["invalid_votes"], selected["votes_cast"])
non_voters = int(tot["registered_voters"] - tot["votes_cast"])

kpi_row1 = st.columns(4)
kpi_row1[0].metric(
    "Registered voters", f"{tot['registered_voters']:,}", border=True,
    help="Electoral roll for the selected constituencies.",
)
kpi_row1[1].metric(
    "Votes cast", f"{tot['votes_cast']:,}", border=True,
    help="Ballots cast, valid and invalid together.",
)
kpi_row1[2].metric(
    "Valid votes", f"{tot['valid_votes']:,}", border=True,
    help="Ballots counted as valid.",
)
kpi_row1[3].metric(
    "Invalid votes", f"{tot['invalid_votes']:,}", border=True,
    help="Ballots rejected as invalid.",
)

kpi_row2 = st.columns(4)
kpi_row2[0].metric(
    "Invalid vote rate", f"{invalid_rate:.2f}%", border=True,
    help="Invalid votes as a share of votes cast.",
)
kpi_row2[1].metric(
    "Turnout", f"{turnout:.2f}%", border=True,
    help="Votes cast as a share of registered voters.",
)
kpi_row2[2].metric(
    "Non-voters", f"{non_voters:,}", border=True,
    help="Registered voters who did not cast a ballot.",
)
kpi_row2[3].metric(
    "Elections shown", f"{selected['year'].nunique()}", border=True,
    help="Number of election years in the current selection.",
)

# --- per-year aggregates --------------------------------------------------
g = selected.groupby("year")[SUM_COLS].sum().reset_index().sort_values("year")
g["invalid_rate"] = g["invalid_votes"] / g["votes_cast"] * 100
g["turnout_rate"] = g["votes_cast"] / g["registered_voters"] * 100
g["non_voters"] = g["registered_voters"] - g["votes_cast"]
g["year"] = g["year"].astype(str)

# --- key insights ---------------------------------------------------------
district_rank = (
    selected.groupby("district_standard")
    .agg(votes_cast=("votes_cast", "sum"), invalid_votes=("invalid_votes", "sum"))
    .reset_index()
)
district_rank["invalid_rate"] = (
    district_rank["invalid_votes"] / district_rank["votes_cast"] * 100
)
district_rank = district_rank.dropna(subset=["invalid_rate"])

insights = [
    f"{selected['constituency_id'].nunique():,} constituency row(s) in view: "
    f"invalid rate **{invalid_rate:.2f}%**, turnout **{turnout:.2f}%**.",
]
if not district_rank.empty:
    worst = district_rank.sort_values("invalid_rate", ascending=False).iloc[0]
    insights.append(
        f"Highest invalid-vote rate: **{worst['district_standard']}** "
        f"({worst['invalid_rate']:.2f}%)."
    )
if len(g) == 2:
    first, last = g.iloc[0], g.iloc[1]
    direction = "rose" if last["invalid_rate"] >= first["invalid_rate"] else "fell"
    insights.append(
        f"Invalid-vote rate {direction} from {first['invalid_rate']:.2f}% "
        f"({first['year']}) to {last['invalid_rate']:.2f}% ({last['year']})."
    )

with st.card(
    "Key insights",
    icon=":material/lightbulb:",
    caption="Computed from the current filter selection",
):
    for line in insights:
        st.markdown(f"- {line}")

overview_tab, districts_tab, turnout_tab, model_tab, method_tab = st.tabs(
    [
        ":material/insert_chart: Overview",
        ":material/map: Districts",
        ":material/groups: Turnout",
        ":material/psychology: Machine learning",
        ":material/description: Data & method",
    ]
)

# ------------------------------- Overview --------------------------------- #
with overview_tab:
    c1, c2 = st.columns(2)
    with c1.card("Invalid vote rate by year", icon=":material/percent:"):
        fig = px.bar(g, x="year", y="invalid_rate", text_auto=".2f")
        fig.update_traces(marker_color=COLORS["bar"], textposition="outside")
        fig.update_yaxes(title="% of votes cast")
        fig.update_xaxes(title="")
        st.plotly_chart(
            style_fig(fig, height=300),
            width="stretch",
            alt="Bar chart of the invalid-vote rate for each selected election year.",
        )
        source(CHART_SOURCE)
    with c2.card("Turnout by year", icon=":material/how_to_vote:"):
        fig = px.bar(g, x="year", y="turnout_rate", text_auto=".1f")
        fig.update_traces(marker_color=COLORS["bar"], textposition="outside")
        fig.update_yaxes(title="% of registered voters")
        fig.update_xaxes(title="")
        st.plotly_chart(
            style_fig(fig, height=300),
            width="stretch",
            alt="Bar chart of turnout as a share of registered voters for each selected year.",
        )
        source(CHART_SOURCE)

    with st.card("Non-voters (registered minus votes cast)", icon=":material/person_off:"):
        fig = px.bar(g, x="year", y="non_voters", text_auto=".3s")
        fig.update_traces(marker_color=COLORS["bar"], textposition="outside")
        fig.update_yaxes(title="People")
        fig.update_xaxes(title="")
        st.plotly_chart(
            style_fig(fig, height=280),
            width="stretch",
            alt="Bar chart of registered voters who did not cast a ballot, per year.",
        )
        source(CHART_SOURCE)

    with st.card("Summary table", icon=":material/table_chart:"):
        summary = g[
            [
                "year", "registered_voters", "votes_cast", "valid_votes",
                "invalid_votes", "invalid_rate", "turnout_rate", "non_voters",
            ]
        ].copy()
        st.dataframe(
            summary.round(2),
            hide_index=True,
            alt="Per-year totals: registered voters, votes cast, valid and invalid votes, invalid rate, turnout and non-voters.",
            column_config={
                "year": "Election (BS)",
                "registered_voters": st.column_config.NumberColumn(format="%,d"),
                "votes_cast": st.column_config.NumberColumn(format="%,d"),
                "valid_votes": st.column_config.NumberColumn(format="%,d"),
                "invalid_votes": st.column_config.NumberColumn(format="%,d"),
                "invalid_rate": st.column_config.NumberColumn("Invalid rate", format="%.2f%%"),
                "turnout_rate": st.column_config.NumberColumn("Turnout", format="%.2f%%"),
                "non_voters": st.column_config.NumberColumn(format="%,d"),
            },
        )

# ------------------------------- Districts -------------------------------- #
with districts_tab:
    const = (
        selected.groupby(["year", "constituency_id", "district_standard"])[SUM_COLS]
        .sum()
        .reset_index()
    )
    const["invalid_rate"] = const["invalid_votes"] / const["votes_cast"] * 100

    top = const.nlargest(15, "invalid_rate").sort_values("invalid_rate")
    top["label"] = top["district_standard"] + " " + top["constituency_id"].str.split("_").str[-1]
    top["year"] = top["year"].astype(str)

    with st.card(
        "Invalid-vote rate — top 15 constituencies",
        icon=":material/leaderboard:",
        caption="% of votes cast",
    ):
        fig = px.bar(top, x="invalid_rate", y="label", color="year", orientation="h",
                     text_auto=".2f")
        fig.update_yaxes(title="", autorange="reversed")
        fig.update_xaxes(title="% of votes cast")
        st.plotly_chart(
            style_fig(fig, height=460),
            width="stretch",
            alt="Horizontal bar chart of the 15 constituencies with the highest invalid-vote rate.",
        )
        source(CHART_SOURCE)

    district = (
        selected.groupby("district_standard")
        .agg(
            constituencies=("constituency_id", "nunique"),
            registered_voters=("registered_voters", "sum"),
            votes_cast=("votes_cast", "sum"),
            invalid_votes=("invalid_votes", "sum"),
        )
        .reset_index()
    )
    district["invalid_rate"] = district["invalid_votes"] / district["votes_cast"] * 100
    district = district.sort_values("invalid_rate", ascending=False).round(2)

    with st.card("Districts ranked by invalid-vote rate", icon=":material/table_chart:"):
        ranking = district.head(20).copy()
        fig = px.bar(ranking, x="invalid_rate", y="district_standard", orientation="h",
                     text_auto=".2f")
        fig.update_yaxes(title="", autorange="reversed")
        fig.update_xaxes(title="% of votes cast")
        st.plotly_chart(
            style_fig(fig, height=560),
            width="stretch",
            alt="Horizontal bar chart ranking the 20 districts with the highest invalid-vote rate.",
        )
        source(CHART_SOURCE)

    with st.card("District detail", icon=":material/table_view:"):
        st.dataframe(
            district.rename(columns={"district_standard": "District"}),
            hide_index=True,
            alt="Table of districts with seat count, registered voters, votes cast, invalid votes and invalid rate.",
            column_config={
                "registered_voters": st.column_config.NumberColumn(format="%,d"),
                "votes_cast": st.column_config.NumberColumn(format="%,d"),
                "invalid_votes": st.column_config.NumberColumn(format="%,d"),
                "invalid_rate": st.column_config.NumberColumn("Invalid rate", format="%.2f%%"),
            },
        )
        st.caption(
            "A verified constituency boundary (GeoJSON) file is not bundled, so areas "
            "are compared with rankings and tables rather than a map."
        )

# -------------------------------- Turnout --------------------------------- #
with turnout_tab:
    with st.card(
        "Turnout vs invalid-vote rate",
        icon=":material/scatter_plot:",
        caption="One dot = one constituency",
    ):
        scatter = selected[["turnout_rate", "invalid_rate", "year", "constituency_id"]].copy()
        scatter["year"] = scatter["year"].astype(str)
        fig = px.scatter(scatter, x="turnout_rate", y="invalid_rate", color="year",
                         hover_name="constituency_id", opacity=0.7)
        fig.update_xaxes(title="Turnout rate (% of registered)")
        fig.update_yaxes(title="Invalid rate (% of votes cast)")
        st.plotly_chart(
            style_fig(fig, height=420),
            width="stretch",
            alt="Scatter plot of turnout against invalid-vote rate, one point per constituency.",
        )
        source(CHART_SOURCE)

    with st.card("Correlation between turnout and invalid votes", icon=":material/functions:"):
        corr = pd.DataFrame(
            [
                {
                    "Election (BS)": int(year),
                    "Seats": len(frame),
                    "Pearson (turnout vs invalid)": round(
                        float(frame["turnout_rate"].corr(frame["invalid_rate"])), 3
                    ),
                    # Spearman = Pearson on ranks (avoids a scipy dependency).
                    "Spearman (turnout vs invalid)": round(
                        float(frame["turnout_rate"].rank().corr(frame["invalid_rate"].rank())), 3
                    ),
                }
                for year, frame in selected.groupby("year")
            ]
        )
        st.dataframe(
            corr,
            hide_index=True,
            alt="Table of Pearson and Spearman correlations between turnout and invalid-vote rate per year.",
        )
        st.caption(
            "Correlation is descriptive, not causal. With two elections and no "
            "demographic or administrative variables, no cause can be claimed."
        )

# ---------------------------- Machine learning ---------------------------- #
with model_tab:
    predictions = _load_table(f"invalid_rate_predictions_{PREDICTION_YEAR}.csv")
    metrics = _load_table("model_metrics.csv")
    importance = _load_table("feature_importance.csv")
    metadata = _load_metadata()

    if predictions is None:
        st.info(
            "The machine-learning outputs were not found. Train the model in the "
            "analytics project first:\n\n"
            "```\npython -m src.model_training\npython -m src.prediction --year 2082\n```"
        )
    else:
        model_metrics = metadata.get("metrics", {})
        features = metadata.get("features", [])
        scheme = metadata.get("evaluation_scheme", "")

        st.subheader("Model card", anchor=False, icon=":material/model_training:")
        cols = st.columns(5)
        cols[0].metric("Algorithm", metadata.get("recommended_model", "—"), border=True)
        cols[1].metric("Feature track", metadata.get("track", "—"), border=True)
        cols[2].metric("Features", f"{len(features)}", border=True)
        cols[3].metric(
            "MAE (pp)",
            f"{model_metrics.get('mae', float('nan')):.2f}",
            border=True,
            help="Mean absolute error in percentage points. Lower is better.",
        )
        cols[4].metric(
            "R²",
            f"{model_metrics.get('r2', float('nan')):.2f}",
            border=True,
            help="Share of variance explained. The baseline always predicts the mean.",
        )
        st.caption(
            f"Features: {', '.join(features) or '—'}. MAE is the average error in "
            "percentage points; lower is better and the baseline always predicts "
            "the mean."
        )

        c1, c2 = st.columns(2)
        with c1.card("Algorithm comparison", icon=":material/compare_arrows:"):
            if metrics is not None and scheme in set(metrics["scheme"]):
                comparison = (
                    metrics.loc[metrics["scheme"] == scheme, ["model", "mae"]]
                    .sort_values("mae", ascending=False)
                    .rename(columns={"model": "Algorithm", "mae": "MAE (pp)"})
                )
                fig = px.bar(comparison, x="MAE (pp)", y="Algorithm", orientation="h",
                             text_auto=".2f")
                fig.update_yaxes(title="")
                st.plotly_chart(
                    style_fig(fig, height=60 + 30 * len(comparison)),
                    width="stretch",
                    alt="Bar chart comparing algorithms by mean absolute error; lower is better.",
                )
                source("Computed by src/model_training.py under GroupKFold by district.")
            else:
                st.caption("No algorithm comparison table found.")
        with c2.card("Feature importance", icon=":material/bar_chart:"):
            if importance is not None:
                imp = importance.sort_values("importance_mean")
                fig = px.bar(imp, x="importance_mean", y="feature", orientation="h",
                             text_auto=".2f")
                fig.update_yaxes(title="")
                st.plotly_chart(
                    style_fig(fig, height=60 + 30 * len(imp)),
                    width="stretch",
                    alt="Bar chart of permutation feature importance; larger means a bigger accuracy drop when the feature is shuffled.",
                )
                source("Permutation importance: accuracy drop when a feature is shuffled.")
            else:
                st.caption("No feature importance table found.")

        c3, c4 = st.columns([1.5, 1])
        with c3.card("Predicted vs actual", icon=":material/insights:"):
            sc = predictions[["invalid_rate", "predicted_invalid_rate"]].dropna()
            lo, hi = float(sc.min().min()), float(sc.max().max())
            fig = px.scatter(sc, x="invalid_rate", y="predicted_invalid_rate",
                             title=f"{PREDICTION_YEAR} constituency-level comparison")
            fig.add_shape(type="line", x0=lo, y0=lo, x1=hi, y1=hi,
                          line=dict(dash="dash", color=COLORS["muted"]))
            fig.update_xaxes(title="Actual (%)")
            fig.update_yaxes(title="Predicted (%)")
            st.plotly_chart(
                style_fig(fig, height=380),
                width="stretch",
                alt="Scatter plot of predicted against actual invalid-vote rate, with a dashed 45-degree reference line.",
            )
        with c4.card("Predicted risk bands", icon=":material/stacked_bar_chart:"):
            bands = (
                predictions["risk_band"].value_counts().reindex(RISK_ORDER).fillna(0)
                .astype(int).reset_index()
            )
            bands.columns = ["Risk band", "Constituencies"]
            fig = px.bar(bands, x="Risk band", y="Constituencies", text_auto=True,
                         title=f"{PREDICTION_YEAR}")
            fig.update_xaxes(title="")
            st.plotly_chart(
                style_fig(fig, height=380),
                width="stretch",
                alt="Bar chart of how many constituencies fall into each predicted risk band.",
            )

        with st.card("Highest predicted risk", icon=":material/priority_high:"):
            risk_view = predictions[
                ["risk_rank", "risk_band", "district_standard", "constituency_id",
                 "predicted_invalid_rate", "invalid_rate", "prediction_error_pp", "registered_voters"]
            ].copy()
            st.dataframe(
                risk_view.head(30), hide_index=True,
                alt="Table of the 30 constituencies with the highest predicted invalid-vote rate, with risk band, predicted and actual rate, error and registered voters.",
                column_config={
                    "risk_rank": st.column_config.NumberColumn("Rank", format="%d"),
                    "district_standard": "District",
                    "constituency_id": "Constituency",
                    "predicted_invalid_rate": st.column_config.NumberColumn("Predicted", format="%.2f%%"),
                    "invalid_rate": st.column_config.NumberColumn("Actual", format="%.2f%%"),
                    "prediction_error_pp": st.column_config.NumberColumn("Error (pp)", format="%+.2f"),
                    "registered_voters": st.column_config.NumberColumn("Registered", format="%,d"),
                },
            )
            st.caption(
                "Predicted invalid rate is an indicative risk level for comparing "
                "areas, not an exact forecast. The actual rate is shown next to it."
            )

        with st.expander("Full model evaluation (all schemes and algorithms)",
                         icon=":material/science:"):
            if metrics is not None:
                st.dataframe(
                    metrics.round(4),
                    hide_index=True,
                    alt="Full evaluation table of every model and scheme with error metrics.",
                )
            for item in metadata.get("limitations", []):
                st.markdown(f"- {item}")

# ----------------------------- Data & method ------------------------------ #
with method_tab:
    with st.card("National totals check (dataset vs ECN)", icon=":material/fact_check:"):
        st.dataframe(
            report.reset_index(),
            hide_index=True,
            alt="Table comparing the dataset's national sums with the ECN national totals per year and showing the verification status.",
        )
        st.caption(
            "VERIFIED means the sum of the constituency rows equals the ECN national "
            "total. 2082 does not reconcile and is shown as indicative only."
        )

    with st.card("What this analysis can and cannot say", icon=":material/rule:"):
        st.markdown(
            "- It **can** describe how invalid-vote rates differ between districts and "
            "between the two elections, and rank areas by predicted risk.\n"
            "- It **cannot** explain *why* invalid votes happen: no literacy, "
            "voter-education or ballot-design variables are available.\n"
            "- Correlations are **descriptive, not causal**; only two elections are covered.\n"
            "- FPTP and PR are **different ballots** and are never compared."
        )

    st.download_button(
        "Download the current selection (CSV)",
        data=selected.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"nepal_invalid_votes_selection_{'-'.join(map(str, sorted(years)))}.csv",
        mime="text/csv",
        icon=":material/download:",
    )
