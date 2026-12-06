"""Home Dashboard view for Nirnay."""

import html

import pandas as pd
import streamlit as st

from src.models import (
    CaseSummary,
    PIPELINE_STEPS,
    completed_pipeline_steps,
    schema_as_records,
)
from views.common import navigate_to


def render(case_summary: CaseSummary) -> None:
    """Render the minimal Nirnay hero landing screen with schema details expander."""
    st.title("Nirnay")
    st.markdown(
        f"""
        <div class="nirnay-card">
            <p style="margin:0; font-size:1.05rem; color:#334155;">
                Verify <strong>{html.escape(case_summary.scenario_name)}</strong> documents,
                spot contradictions and missing facts, and generate a transparent audit report.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.button(
        "Start Audit →",
        key="start_audit_cta",
        type="primary",
        on_click=navigate_to,
        args=("Document Upload",),
        width="stretch",
    )
    st.button(
        "Audit History",
        key="home_audit_history",
        on_click=navigate_to,
        args=("Audit History",),
        width="stretch",
    )

    with st.expander("View audited permit schema & pipeline details"):
        completed_count = completed_pipeline_steps(case_summary)
        total_pipeline = len(PIPELINE_STEPS)
        st.progress(
            completed_count / total_pipeline,
            text=f"Case Audit Pipeline: {completed_count} of {total_pipeline} stages complete",
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Documents", case_summary.documents_count)
        c2.metric("Evidence", case_summary.evidence_count)
        c3.metric("Conflicts", case_summary.conflicts_count)
        c4.metric("Status", case_summary.decision_status)

        st.dataframe(pd.DataFrame(schema_as_records()), width="stretch", hide_index=True)
