"""Conflict Detection, Resolution & Missing Information view for Nirnay."""

import html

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
    """Render conflict comparison cards, resolution controls, and missing checklist."""
    st.header("Conflict Detection")
    st.caption("Review contradictions across documents and check for missing required facts.")

    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    if not evidence_items:
        st.info("No extracted evidence yet. Run Evidence Analysis first.")
        st.button(
            "← Back to Evidence Analysis",
            on_click=navigate_to,
            args=("Evidence Analysis",),
            width="stretch",
        )
        return

    analysis: AnalysisResult | None = st.session_state.get("analysis_result")
    if analysis is None:
        analysis = analyze_evidence(evidence_items)
        prev_count = case_summary.conflicts_count
        apply_analysis_result(analysis, case_summary)
        if case_summary.conflicts_count != prev_count:
            st.rerun()

    if not analysis.conflicts:
        st.markdown(
            '<div class="nirnay-card"><strong>✓ No cross-document conflicts detected.</strong></div>',
            unsafe_allow_html=True,
        )
    else:
        for idx, conflict in enumerate(analysis.conflicts):
            status_label = "Resolved ✓" if conflict.resolved else "Needs Resolution"
            with st.container(border=True):
                st.markdown(
                    f"<strong>{conflict.conflict_id} — <code>{html.escape(conflict.field)}</code></strong> "
                    f"<span style='color:#475569;'>({status_label})</span>",
                    unsafe_allow_html=True,
                )

                option_labels = {
                    item.evidence_id: (
                        f"{item.evidence_id}: {item.value} — {item.source_reference}"
                    )
                    for item in conflict.items
                }
                default_idx = 0
                if conflict.chosen_evidence_id in option_labels:
                    default_idx = list(option_labels.keys()).index(conflict.chosen_evidence_id)

                for item in conflict.items:
                    is_chosen = conflict.chosen_evidence_id == item.evidence_id
                    opt_cls = (
                        "nirnay-option-card nirnay-option-selected"
                        if is_chosen
                        else "nirnay-option-card"
                    )
                    st.markdown(
                        f'<div class="{opt_cls}">'
                        f"<strong>{html.escape(item.evidence_id)}: {html.escape(str(item.value))}</strong><br>"
                        f'<span style="font-size:0.9rem; color:#475569;">'
                        f"{html.escape(item.extracted_statement)} ({html.escape(item.source_reference)})"
                        f"</span></div>",
                        unsafe_allow_html=True,
                    )

                chosen_id = st.radio(
                    f"Choose authoritative source for {conflict.field}",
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
                if st.button(
                    "Resolve Conflict",
                    key=f"resolve_btn_{conflict.conflict_id}",
                    width="stretch",
                ):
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

    if analysis.missing_fields:
        st.subheader("Missing Required Information")
        with st.container(border=True):
            for field_name in analysis.missing_fields:
                desc = SCHEMA_DESCRIPTIONS.get(field_name, "")
                st.markdown(f"- **`{field_name}`** — {desc}")
    else:
        st.caption("✓ All required Community Workshop Permit fields are present.")

    st.button(
        "Continue →",
        key="conflicts_continue_btn",
        type="primary",
        on_click=navigate_to,
        args=("Decision Report",),
        width="stretch",
    )
