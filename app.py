"""Main Streamlit entry point for Nirnay."""

import streamlit as st

from src.models import (
    NAV_SECTIONS,
    PIPELINE_STEPS,
    CaseSummary,
    completed_pipeline_steps,
    format_nav_label,
    init_case_summary,
)
from views import render_page


def inject_neutral_styles() -> None:
    """Apply clean, light/dark-compatible neutral styling for cards and progress pills."""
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
        .nirnay-step-pill {
            border: 1px solid rgba(148, 163, 184, 0.28);
            background-color: rgba(148, 163, 184, 0.06);
            border-radius: 999px;
            padding: 0.35rem 0.4rem;
            margin-bottom: 0.75rem;
            font-size: 0.78rem;
            font-weight: 500;
            text-align: center;
            opacity: 0.8;
        }
        .nirnay-step-active {
            border-color: rgba(59, 130, 246, 0.75);
            background-color: rgba(59, 130, 246, 0.14);
            font-weight: 700;
            opacity: 1;
        }
        .nirnay-step-done {
            border-color: rgba(34, 197, 94, 0.55);
            background-color: rgba(34, 197, 94, 0.12);
            opacity: 1;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> CaseSummary:
    """Initialize active case summary, documents, and evidence in session state."""
    if "case_summary" not in st.session_state:
        st.session_state["case_summary"] = init_case_summary()
    if "documents" not in st.session_state:
        st.session_state["documents"] = []
    if "evidence_items" not in st.session_state:
        st.session_state["evidence_items"] = []
    if "extraction_mode" not in st.session_state:
        st.session_state["extraction_mode"] = ""
    if "analysis_result" not in st.session_state:
        st.session_state["analysis_result"] = None
    if "decision_result" not in st.session_state:
        st.session_state["decision_result"] = None
    if "last_audit_id" not in st.session_state:
        st.session_state["last_audit_id"] = None
    return st.session_state["case_summary"]


def render_sidebar(case_summary: CaseSummary) -> str:
    """Render sidebar branding, numbered navigation radio, and active case status."""
    st.sidebar.title("Nirnay")
    st.sidebar.caption("Evidence Verification & Decision Auditing")
    st.sidebar.markdown("---")

    selected_page = st.sidebar.radio(
        "Navigation",
        NAV_SECTIONS,
        format_func=format_nav_label,
        key="nav_section",
    )

    completed_count = completed_pipeline_steps(case_summary)
    st.sidebar.markdown("---")
    st.sidebar.caption(f"**Scenario:** {case_summary.scenario_name}")
    st.sidebar.caption(f"**Case ID:** `{case_summary.case_id}`")
    st.sidebar.caption(f"**Status:** {case_summary.decision_status}")
    st.sidebar.caption(f"**Pipeline:** {completed_count} / {len(PIPELINE_STEPS)} stages")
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
