"""Rule-Based Decision Report view for Nirnay."""

import pandas as pd
import streamlit as st

from src.audit import build_audit_record
from src.database import DEFAULT_DB_PATH, save_audit_record
from src.decision_engine import evaluate_permit_decision
from src.models import (
    AnalysisResult,
    CaseSummary,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
    evidence_as_records,
)
from views.common import navigate_to


def apply_decision_result(
    decision: DecisionResult,
    case_summary: CaseSummary,
) -> None:
    """Store decision output and update active CaseSummary status and reliability."""
    st.session_state["decision_result"] = decision
    st.session_state["last_audit_id"] = None
    case_summary.decision_status = decision.outcome
    case_summary.reliability_pct = decision.reliability_pct


def render(case_summary: CaseSummary) -> None:
    """Render the transparent rule-based decision, reliability gauge, and rule trace."""
    st.header("Decision Report")
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    analysis: AnalysisResult | None = st.session_state.get("analysis_result")
    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    documents: list[ExtractedDocument] = st.session_state.get("documents", [])

    if analysis is None:
        st.info("No conflict & missing-field analysis yet. Run Conflict Detection first.")
        st.button(
            "Go to Conflict Detection",
            on_click=navigate_to,
            args=("Conflict Detection",),
        )
        return

    decision: DecisionResult | None = st.session_state.get("decision_result")
    if decision is None or st.button("Re-evaluate Decision"):
        decision = evaluate_permit_decision(
            analysis,
            evidence_items,
            docs_count=len(documents),
        )
        apply_decision_result(decision, case_summary)

    if decision.outcome == "APPROVE":
        st.success(f"**Decision: {decision.outcome}** — {decision.explanation}")
    elif decision.outcome == "NEEDS REVIEW":
        st.warning(f"**Decision: {decision.outcome}** — {decision.explanation}")
    else:
        st.error(f"**Decision: {decision.outcome}** — {decision.explanation}")

    if st.button("Save Audit Snapshot", type="primary"):
        try:
            record = build_audit_record(
                case_summary=case_summary,
                documents=documents,
                evidence_items=evidence_items,
                analysis=analysis,
                decision=decision,
            )
            saved_id = save_audit_record(record, db_path=DEFAULT_DB_PATH)
            st.session_state["last_audit_id"] = saved_id
        except ValueError as exc:
            st.error(str(exc))

    last_audit_id = st.session_state.get("last_audit_id")
    if last_audit_id:
        st.info(f"Saved immutable audit snapshot: `{last_audit_id}` (viewable in Audit History).")

    st.subheader("Evidence Reliability & Uncertainty")
    rel_col, info_col = st.columns([1, 2])
    rel_col.metric("Reliability Indicator", f"{decision.reliability_pct}%")
    rel_col.progress(decision.reliability_pct / 100)
    with info_col:
        st.caption(decision.reliability_label)
        if decision.uncertainty_notes:
            for note in decision.uncertainty_notes:
                st.markdown(f"- {note}")
        else:
            st.markdown("- No completeness or consistency deductions detected.")

    st.subheader("Deterministic Rule Trace")
    rule_rows = [
        {
            "Rule ID": check.rule_id,
            "Rule": check.rule_name,
            "Result": "PASS" if check.passed else "FAIL",
            "Explanation": check.detail,
        }
        for check in decision.rule_checks
    ]
    st.dataframe(pd.DataFrame(rule_rows), width="stretch", hide_index=True)

    st.subheader("Supporting Evidence Considered")
    if evidence_items:
        st.dataframe(
            pd.DataFrame(evidence_as_records(evidence_items)),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No supporting evidence items recorded.")
