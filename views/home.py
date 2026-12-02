"""Home Dashboard view for Nirnay."""

import pandas as pd
import streamlit as st

from src.models import CaseSummary, schema_as_records

WORKFLOW_STEPS: tuple[str, ...] = (
    "1. Document Upload",
    "2. Text Extraction",
    "3. AI Evidence Extraction",
    "4. Evidence Validation",
    "5. Conflict & Missing Info",
    "6. Rule-Based Decision",
    "7. Confidence & Uncertainty",
    "8. Audit Trail",
    "9. Outcome Feedback",
)


def render(case_summary: CaseSummary) -> None:
    """Render the main Nirnay overview, active case KPIs, workflow, and permit schema."""
    st.title("Nirnay")
    st.caption(
        "AI-Powered Evidence Verification & Decision Auditing System — "
        "TrustChain AI (SpectoV National Hackathon 2026)"
    )

    st.markdown(
        f"""
        <div class="nirnay-card">
            <strong>Active Demo Scenario:</strong> {case_summary.scenario_name} (fictional, low-stakes)<br>
            <span>
                Nirnay verifies evidence from supporting documents, highlights contradictions and
                missing facts, applies transparent decision rules, and logs an auditable trail.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Documents", case_summary.documents_count)
    col2.metric("Evidence Items", case_summary.evidence_count)
    col3.metric("Conflicts", case_summary.conflicts_count)
    col4.metric("Decision Status", case_summary.decision_status)

    st.subheader("Auditing Workflow")
    row_one = st.columns(5)
    for col, step in zip(row_one, WORKFLOW_STEPS[:5]):
        col.markdown(
            f'<div class="nirnay-step">{step}</div>',
            unsafe_allow_html=True,
        )

    row_two = st.columns(4)
    for col, step in zip(row_two, WORKFLOW_STEPS[5:]):
        col.markdown(
            f'<div class="nirnay-step">{step}</div>',
            unsafe_allow_html=True,
        )

    st.subheader("Community Workshop Permit — Audited Evidence Schema")
    schema_df = pd.DataFrame(schema_as_records())
    st.dataframe(schema_df, use_container_width=True, hide_index=True)
