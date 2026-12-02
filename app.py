"""Main Streamlit entry point for Nirnay."""

import streamlit as st

from src.models import NAV_SECTIONS, CaseSummary, init_case_summary
from views import render_page


def inject_neutral_styles() -> None:
    """Apply clean, light/dark-compatible neutral styling for dashboard cards and steps."""
    st.markdown(
        """
        <style>
        .nirnay-card {
            border: 1px solid rgba(148, 163, 184, 0.30);
            background-color: rgba(148, 163, 184, 0.08);
            border-radius: 10px;
            padding: 1rem 1.25rem;
            margin-bottom: 1.25rem;
            line-height: 1.55;
        }
        .nirnay-step {
            border: 1px solid rgba(148, 163, 184, 0.28);
            background-color: rgba(148, 163, 184, 0.06);
            border-radius: 8px;
            padding: 0.65rem 0.75rem;
            margin-bottom: 0.5rem;
            font-size: 0.88rem;
            font-weight: 500;
            text-align: center;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> CaseSummary:
    """Initialize active case summary in Streamlit session state on first load."""
    if "case_summary" not in st.session_state:
        st.session_state["case_summary"] = init_case_summary()
    return st.session_state["case_summary"]


def render_sidebar(case_summary: CaseSummary) -> str:
    """Render sidebar branding, navigation radio, and active case status."""
    st.sidebar.title("Nirnay")
    st.sidebar.caption("Evidence Verification & Decision Auditing")
    st.sidebar.markdown("---")

    selected_page = st.sidebar.radio(
        "Navigation",
        NAV_SECTIONS,
        key="nav_section",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(f"**Scenario:** {case_summary.scenario_name}")
    st.sidebar.caption(f"**Case ID:** `{case_summary.case_id}`")
    st.sidebar.caption(f"**Status:** {case_summary.decision_status}")
    st.sidebar.caption(
        f"**Docs / Evidence / Conflicts:** "
        f"{case_summary.documents_count} / {case_summary.evidence_count} / {case_summary.conflicts_count}"
    )
    return selected_page


def main() -> None:
    """Configure page layout, initialize state, and render the selected Nirnay screen."""
    st.set_page_config(
        page_title="Nirnay",
        page_icon="⚖️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_neutral_styles()
    case_summary = init_session_state()
    selected_page = render_sidebar(case_summary)
    render_page(selected_page, case_summary)


if __name__ == "__main__":
    main()
