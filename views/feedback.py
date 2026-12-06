"""Post-Decision Outcome Feedback & Reliability Analytics view for Nirnay."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.database import (
    DEFAULT_DB_PATH,
    FAILURE_STAGES,
    VALID_OUTCOMES,
    compute_feedback_stats,
    list_audit_records,
    list_feedback,
    save_feedback,
)
from src.models import CaseSummary
from views.common import navigate_to


def _build_feedback_chart(stats: dict) -> go.Figure:
    """Create a Plotly bar chart comparing exact matches and mismatch failure stages."""
    labels = ["Exact Match"] + list(stats["failure_counts"].keys())
    values = [stats["matched"]] + list(stats["failure_counts"].values())
    colors = ["#16A34A"] + ["#EF4444"] * len(stats["failure_counts"])

    fig = go.Figure(data=[go.Bar(x=labels, y=values, marker_color=colors)])
    fig.update_layout(
        title="Decision Agreement & Failure Stage Breakdown",
        yaxis_title="Count",
        height=320,
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render(
    case_summary: CaseSummary,
    db_path: Path | str | None = None,
) -> None:
    """Render outcome feedback submission, agreement metrics, and Plotly analytics."""
    st.header("Outcome Feedback")
    st.caption("Compare Nirnay's predicted decisions with verified real-world outcomes.")

    target_db = db_path if db_path is not None else DEFAULT_DB_PATH
    audit_records = list_audit_records(target_db)

    if not audit_records:
        st.info(
            "No saved audit snapshots yet. Evaluate a case in **Decision Report** "
            "and click **Save Audit Snapshot** first."
        )
        st.button(
            "Go to Decision Report",
            on_click=navigate_to,
            args=("Decision Report",),
            width="stretch",
        )
        return

    audit_ids = [row["audit_id"] for row in audit_records]
    audit_lookup = {row["audit_id"]: row for row in audit_records}
    last_id = st.session_state.get("last_audit_id")
    default_idx = audit_ids.index(last_id) if last_id in audit_ids else 0

    with st.container(border=True):
        selected_audit_id = st.selectbox(
            "Audit Snapshot",
            options=audit_ids,
            index=default_idx,
            format_func=lambda aid: f"{aid} — Predicted: {audit_lookup[aid]['decision_outcome']}",
            key="feedback_audit_id",
        )

        c1, c2 = st.columns(2)
        actual_outcome = c1.selectbox(
            "Verified Actual Outcome",
            options=list(VALID_OUTCOMES),
            key="feedback_actual_outcome",
        )
        failure_stage = c2.selectbox(
            "Failure Stage (if mismatched)",
            options=list(FAILURE_STAGES),
            key="feedback_failure_stage",
        )
        notes = st.text_input(
            "Reviewer Notes",
            placeholder="Optional notes on what happened after the decision...",
            key="feedback_notes",
        )

        if st.button("Record Outcome Feedback", type="primary", width="stretch"):
            try:
                fb_id = save_feedback(
                    audit_id=selected_audit_id,
                    actual_outcome=actual_outcome,
                    failure_stage=failure_stage,
                    notes=notes,
                    db_path=target_db,
                )
                st.success(f"Recorded outcome feedback `{fb_id}`.")
            except ValueError as exc:
                st.error(str(exc))

    stats = compute_feedback_stats(target_db)
    with st.container(border=True):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Reviewed", stats["total"])
        m2.metric("Matches", stats["matched"])
        m3.metric("Mismatches", stats["mismatched"])
        m4.metric(
            "Agreement",
            f"{stats['accuracy_pct']}%" if stats["accuracy_pct"] is not None else "—",
        )

        if stats["total"] > 0:
            st.plotly_chart(
                _build_feedback_chart(stats),
                width="stretch",
                config={"displayModeBar": False},
            )
            feedback_rows = [
                {
                    "Feedback ID": row["feedback_id"],
                    "Audit ID": row["audit_id"],
                    "Predicted": row["predicted_outcome"],
                    "Actual": row["actual_outcome"],
                    "Match": "Yes" if row["matched"] else "No",
                    "Failure Stage": row["failure_stage"],
                    "Notes": row["notes"],
                }
                for row in list_feedback(target_db)
            ]
            st.dataframe(pd.DataFrame(feedback_rows), width="stretch", hide_index=True)
