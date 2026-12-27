"""Combined Nepal election analytics + ballot-practice app.

Run with:  streamlit run app.py
Pages:     Dashboard  |  Practice ballot  |  Practice results
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.theme import apply_theme

DOC_PDF = Path(__file__).parent / "Sahi_Mat_Nepal_Documentation.pdf"

st.set_page_config(
    page_title="Sahi Mat Nepal",
    page_icon=":material/how_to_vote:",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()

PAGES = [
    st.Page(
        "pages/1_dashboard.py",
        title="Dashboard",
        icon=":material/bar_chart:",
        default=True,
    ),
    st.Page(
        "pages/2_practice_ballot.py",
        title="Practice ballot",
        icon=":material/how_to_vote:",
    ),
    st.Page(
        "pages/3_practice_results.py",
        title="Practice results",
        icon=":material/insights:",
    ),
]

st.navigation(PAGES).run()

# Shared sidebar footer (rendered on every page, below that page's own widgets).
with st.sidebar:
    st.divider()
    if DOC_PDF.exists():
        st.download_button(
            "Download project documentation",
            data=DOC_PDF.read_bytes(),
            file_name=DOC_PDF.name,
            mime="application/pdf",
            icon=":material/picture_as_pdf:",
            width="stretch",
            help="Full technical documentation of the project as a PDF.",
        )
    st.caption(
        "Sahi Mat Nepal — House of Representatives (FPTP) analytics and an "
        "anonymous ballot-practice tool."
    )
