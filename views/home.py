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
    """Render the main Nirnay overview, pipeline progress, KPIs, and permit schema."""
    st.title("Nirnay")
    st.caption(
        "AI-Powered Evidence Verification & Decision Auditing System — "
        "TrustChain AI (SpectoV National Hackathon 2026)"
    )

    safe_scenario = html.escape(case_summary.scenario_name)
    st.markdown(
        f"""
        <div class="nirnay-card">
            <strong>Active Demo Scenario:</strong> {safe_scenario} (fictional, low-stakes)<br>
            <span>
                Nirnay verifies evidence from supporting documents, highlights contradictions and
                missing facts, applies transparent decision rules, and logs an auditable trail.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    action_col, _ = st.columns([1, 3])
    action_col.button(
        "Start Audit →",
        key="start_audit_cta",
        type="primary",
        on_click=navigate_to,
        args=("Document Upload",),
        width="stretch",
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Documents", case_summary.documents_count)
    col2.metric("Evidence Items", case_summary.evidence_count)
    col3.metric("Conflicts", case_summary.conflicts_count)
    col4.metric("Decision Status", case_summary.decision_status)

    completed_count = completed_pipeline_steps(case_summary)
    total_pipeline = len(PIPELINE_STEPS)

    st.subheader("Case Audit Pipeline Progress")
    st.progress(
        completed_count / total_pipeline,
        text=f"Audit Pipeline: {completed_count} of {total_pipeline} stages complete",
    )

    row_one = st.columns(5)
    for idx, (col, step) in enumerate(zip(row_one, PIPELINE_STEPS[:5]), start=1):
        css_class = "nirnay-step nirnay-step-done" if idx <= completed_count else "nirnay-step"
        prefix = "✓ " if idx <= completed_count else ""
        col.markdown(
            f'<div class="{css_class}">{prefix}{idx}. {html.escape(step)}</div>',
            unsafe_allow_html=True,
        )

    row_two = st.columns(4)
    for idx, (col, step) in enumerate(zip(row_two, PIPELINE_STEPS[5:]), start=6):
        css_class = "nirnay-step nirnay-step-done" if idx <= completed_count else "nirnay-step"
        prefix = "✓ " if idx <= completed_count else ""
        col.markdown(
            f'<div class="{css_class}">{prefix}{idx}. {html.escape(step)}</div>',
            unsafe_allow_html=True,
        )

    st.subheader("Community Workshop Permit — Audited Evidence Schema")
    schema_df = pd.DataFrame(schema_as_records())
    st.dataframe(schema_df, width="stretch", hide_index=True)
