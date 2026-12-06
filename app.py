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
    """Apply clean, airy light-theme wizard styling centered around ~680px."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
        }
        .block-container {
            max-width: 680px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        h1, h2, h3, h4, p, span, label, div {
            color: #0F172A;
        }
        .nirnay-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            line-height: 1.6;
        }
        .nirnay-option-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.5rem;
        }
        .nirnay-option-selected {
            background-color: #EFF6FF;
            border: 2px solid #3B82F6;
        }
        .nirnay-hero-approve {
            background-color: #F0FDF4;
            border: 1px solid #BBF7D0;
            border-left: 5px solid #16A34A;
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .nirnay-hero-review {
            background-color: #FFFBEB;
            border: 1px solid #FDE68A;
            border-left: 5px solid #F59E0B;
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .nirnay-hero-insufficient {
            background-color: #FEF2F2;
            border: 1px solid #FECACA;
            border-left: 5px solid #EF4444;
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .nirnay-step-counter {
            text-align: right;
            font-size: 0.85rem;
            font-weight: 600;
            color: #475569;
        }
        .stButton > button[kind="primary"] {
            background-color: #3B82F6;
            border-color: #3B82F6;
            color: #FFFFFF;
            border-radius: 10px;
            font-weight: 600;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #2563EB;
            border-color: #2563EB;
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        @media (max-width: 640px) {
            [data-testid="stPlotlyChart"] {
                overflow-x: auto;
            }
            [data-testid="stPlotlyChart"] > div {
                min-width: 560px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> CaseSummary:
    """Initialize active case summary and workflow state in session_state."""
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
    if "selected_sample_key" not in st.session_state:
        st.session_state["selected_sample_key"] = None
    return st.session_state["case_summary"]


def render_sidebar(case_summary: CaseSummary) -> str:
    """Render collapsed quick-jump sidebar navigation and active case status."""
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
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    inject_neutral_styles()
    case_summary = init_session_state()
    selected_page = render_sidebar(case_summary)
    render_page(selected_page, case_summary)


if __name__ == "__main__":
    main()
