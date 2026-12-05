"""Audit History view for Nirnay."""

from pathlib import Path

import pandas as pd
import streamlit as st

from src.audit import audit_record_to_json
from src.database import DEFAULT_DB_PATH, get_audit_record, list_audit_records
from src.models import CaseSummary


def render(
    case_summary: CaseSummary,
    db_path: Path | str | None = None,
) -> None:
    """Render immutable SQLite audit snapshots with JSON inspection and download."""
    st.header("Audit History")
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    target_db = db_path if db_path is not None else DEFAULT_DB_PATH
    records = list_audit_records(target_db)

    if not records:
        st.info(
            "No audit snapshots saved yet. Evaluate a case in **Decision Report** "
            "and click **Save Audit Snapshot**."
        )
        return

    st.subheader(f"Saved Audit Snapshots ({len(records)})")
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

    st.download_button(
        label="Download Audit JSON",
        data=audit_record_to_json(snapshot),
        file_name=f"{selected_id}.json",
        mime="application/json",
    )

    with st.expander("View Full JSON Audit Trail"):
        st.json(snapshot)
