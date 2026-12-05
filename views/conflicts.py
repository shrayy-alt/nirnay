"""Conflict Detection, Resolution & Missing Information view for Nirnay."""

import pandas as pd
import streamlit as st

from src.analyzer import (
    analyze_evidence,
    compute_effective_values,
    resolve_conflict,
)
from src.models import (
    AnalysisResult,
    CaseSummary,
    EvidenceItem,
    PERMIT_SCHEMA_FIELDS,
)
from views.common import navigate_to

SCHEMA_DESCRIPTIONS: dict[str, str] = {
    str(item["field"]): str(item["description"]) for item in PERMIT_SCHEMA_FIELDS
}


def apply_analysis_result(result: AnalysisResult, case_summary: CaseSummary) -> None:
    """Store analysis results and sync unresolved conflict count to CaseSummary."""
    st.session_state["analysis_result"] = result
    st.session_state["decision_result"] = None
    case_summary.conflicts_count = sum(1 for c in result.conflicts if not c.resolved)
    case_summary.decision_status = "Pending"
    case_summary.reliability_pct = None


def render(case_summary: CaseSummary) -> None:
    """Render detected conflicts with resolution controls and missing-field checklist."""
    st.header("Conflict Detection")
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    if not evidence_items:
        st.info("No extracted evidence yet. Run Evidence Analysis first.")
        st.button(
            "Go to Evidence Analysis",
            on_click=navigate_to,
            args=("Evidence Analysis",),
        )
        return

    analysis: AnalysisResult | None = st.session_state.get("analysis_result")
    if analysis is None or st.button("Re-run Conflict & Missing Check"):
        analysis = analyze_evidence(evidence_items)
        apply_analysis_result(analysis, case_summary)

    unresolved_count = sum(1 for c in analysis.conflicts if not c.resolved)
    resolved_count = sum(1 for c in analysis.conflicts if c.resolved)

    m1, m2, m3 = st.columns(3)
    m1.metric("Unresolved Conflicts", unresolved_count)
    m2.metric("Resolved Conflicts", resolved_count)
    m3.metric("Missing Required Fields", len(analysis.missing_fields))

    st.subheader("Cross-Document Conflicts")
    if not analysis.conflicts:
        st.success("No cross-document contradictions detected.")
    else:
        for idx, conflict in enumerate(analysis.conflicts):
            status_tag = "Resolved" if conflict.resolved else "Unresolved"
            st.markdown(f"#### {conflict.conflict_id} — `{conflict.field}` ({status_tag})")

            item_cols = st.columns(len(conflict.items))
            for col, item in zip(item_cols, conflict.items):
                with col:
                    st.markdown(
                        f"**{item.evidence_id}: `{item.value}`**  \n"
                        f"{item.extracted_statement}  \n"
                        f"*Source:* `{item.source_reference}`"
                    )

            if conflict.resolved:
                st.success(
                    f"Resolved using **{conflict.chosen_evidence_id}** — "
                    f"{conflict.resolution_note}"
                )

            option_labels = {
                item.evidence_id: f"{item.evidence_id}: {item.value} ({item.source_reference})"
                for item in conflict.items
            }
            default_idx = 0
            if conflict.chosen_evidence_id in option_labels:
                default_idx = list(option_labels.keys()).index(conflict.chosen_evidence_id)

            chosen_id = st.radio(
                f"Select authoritative evidence for {conflict.field}",
                options=list(option_labels.keys()),
                index=default_idx,
                format_func=lambda eid, labels=option_labels: labels[eid],
                key=f"resolve_choice_{conflict.conflict_id}",
            )
            note = st.text_input(
                "Justification note",
                value=conflict.resolution_note,
                placeholder="Explain why this source is authoritative...",
                key=f"resolve_note_{conflict.conflict_id}",
            )
            if st.button("Resolve Conflict", key=f"resolve_btn_{conflict.conflict_id}"):
                try:
                    updated = resolve_conflict(conflict, chosen_id, note)
                    analysis.conflicts[idx] = updated
                    analysis.effective_values = compute_effective_values(
                        evidence_items, analysis.conflicts
                    )
                    apply_analysis_result(analysis, case_summary)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    st.subheader("Missing Required Information")
    if not analysis.missing_fields:
        st.success("All required Community Workshop Permit fields are present.")
    else:
        missing_rows = [
            {
                "Missing Field": field_name,
                "Description": SCHEMA_DESCRIPTIONS.get(field_name, ""),
            }
            for field_name in analysis.missing_fields
        ]
        st.dataframe(pd.DataFrame(missing_rows), width="stretch", hide_index=True)
