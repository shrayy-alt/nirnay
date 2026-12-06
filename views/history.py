"""Audit History view for Nirnay."""

from pathlib import Path

import pandas as pd
import streamlit as st

from src.audit import audit_record_to_json
from src.database import DEFAULT_DB_PATH, get_audit_record, list_audit_records
from src.models import CaseSummary
from src.report_generator import generate_audit_pdf
from views.common import navigate_to


def render(
    case_summary: CaseSummary,
    db_path: Path | str | None = None,
) -> None:
    """Render immutable SQLite audit snapshots with PDF & JSON export."""
    st.header("Audit History")
    st.caption("Inspect saved audit snapshots and download complete PDF or JSON reports.")

    target_db = db_path if db_path is not None else DEFAULT_DB_PATH
    records = list_audit_records(target_db)

    if not records:
        st.info(
            "No audit snapshots saved yet. Evaluate a case in **Decision Report** "
            "and click **Save Audit Snapshot**."
        )
        st.button(
            "Go to Decision Report",
            on_click=navigate_to,
            args=("Decision Report",),
            width="stretch",
        )
        return

    with st.container(border=True):
        summary_df = pd.DataFrame(
            [
                {
                    "Audit ID": row["audit_id"],
                    "Case ID": row["case_id"],
                    "Decision": row["decision_outcome"],
                    "Reliability (%)": row["reliability_pct"],
                    "Timestamp (UTC)": row["created_at"],
                }
                for row in records
            ]
        )
        st.dataframe(summary_df, width="stretch", hide_index=True)

        selected_id = st.selectbox(
            "Inspect Audit Snapshot",
            options=[row["audit_id"] for row in records],
            key="history_selected_audit_id",
        )
        snapshot = get_audit_record(selected_id, target_db)
        if snapshot is None:
            st.warning(f"Audit snapshot '{selected_id}' could not be loaded.")
            return

        st.markdown(f"**Decision:** `{snapshot.get('decision_generated', '')}`")
        st.markdown(f"**Explanation:** {snapshot.get('explanation', '')}")

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            label="Download Complete Report (PDF)",
            data=generate_audit_pdf(snapshot),
            file_name=f"{selected_id}_report.pdf",
            mime="application/pdf",
            width="stretch",
        )
        dl2.download_button(
            label="Download Audit JSON",
            data=audit_record_to_json(snapshot),
            file_name=f"{selected_id}.json",
            mime="application/json",
            width="stretch",
        )

    with st.expander("View Full JSON Audit Trail"):
        st.json(snapshot)

    st.button(
        "Continue to Outcome Feedback →",
        key="history_to_feedback",
        type="primary",
        on_click=navigate_to,
        args=("Outcome Feedback",),
        width="stretch",
    )
