"""Monochrome, professional styling helpers for the combined app.

Colours, fonts, radii, spacing and chart palettes are configured in
``.streamlit/config.toml`` so the look stays consistent and survives Streamlit
upgrades. This module keeps only:

* the shared Plotly figure styling,
* small native helpers (a source note and the practice-data banner),
* the one piece of targeted CSS the four large ballot buttons need.
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

COLORS = {
    "ink": "#111827",
    "muted": "#6B7280",
    "line": "#E5E7EB",
    "paper": "#FFFFFF",
    "panel": "#F6F6F7",
    "valid": "#166534",
    "invalid": "#B91C1C",
    "bar": "#111827",
    "bar_soft": "#9CA3AF",
    "grey": ["#111827", "#4B5563", "#9CA3AF", "#6B7280", "#D1D5DB"],
}

# Targeted CSS: only the four large ballot symbol buttons, keyed by widget key
# (``sym0``..``sym3``). Everything else is themed through config.toml.
_CSS = """
<style>
div.st-key-sym0 button, div.st-key-sym1 button,
div.st-key-sym2 button, div.st-key-sym3 button {
    height: 104px; width: 100%; font-size: 22px; font-weight: 600;
    line-height: 1.3; white-space: normal;
    border: 1.5px solid #D1D5DB; border-radius: 12px;
    transition: background 120ms ease, color 120ms ease, border-color 120ms ease;
}
div.st-key-sym0 button:hover, div.st-key-sym1 button:hover,
div.st-key-sym2 button:hover, div.st-key-sym3 button:hover {
    background: #111827; color: #FFFFFF; border-color: #111827;
}
div.st-key-sym0 button:disabled, div.st-key-sym1 button:disabled,
div.st-key-sym2 button:disabled, div.st-key-sym3 button:disabled {
    opacity: 0.55;
}
</style>
"""


def apply_theme() -> None:
    """Inject the small amount of CSS the ballot buttons need."""
    st.markdown(_CSS, unsafe_allow_html=True)


def source(text: str) -> None:
    """Render a standard source line under a chart, figure or table."""
    st.caption(f"Source: {text}")


def practice_banner() -> None:
    """A prominent, accessible notice that this page shows practice data only."""
    st.warning(
        "Figures here describe the in-app practice ballot and must not be "
        "compared with official invalid-vote results.",
        title="Practice data only",
        icon=":material/warning:",
    )


def style_fig(fig: go.Figure, height: int = 320) -> go.Figure:
    """Apply the shared monochrome Plotly styling to a figure."""
    fig.update_layout(
        template="simple_white",
        height=height,
        font=dict(family="Inter, Roboto, sans-serif", color=COLORS["ink"], size=13),
        margin=dict(l=10, r=10, t=44, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        colorway=COLORS["grey"],
        legend_title_text="",
        title=dict(font=dict(size=15, color=COLORS["ink"]), x=0, xanchor="left"),
    )
    fig.update_xaxes(showgrid=False, linecolor=COLORS["line"], zeroline=False)
    fig.update_yaxes(gridcolor=COLORS["line"], zeroline=False)
    return fig
