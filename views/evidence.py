"""Evidence Analysis view for Nirnay."""

import pandas as pd
import streamlit as st

from src.ai_extractor import extract_evidence_from_documents, has_configured_api_key
from src.models import (
    CaseSummary,
    EvidenceItem,
    ExtractedDocument,
    evidence_as_records,
)
from views.common import navigate_to


def apply_extracted_evidence(
    items: list[EvidenceItem],
    mode: str,
    case_summary: CaseSummary,
) -> None:
    """Store extracted evidence items and reset downstream conflict/decision state."""
    st.session_state["evidence_items"] = items
    st.session_state["extraction_mode"] = mode
    st.session_state["analysis_result"] = None
    st.session_state["decision_result"] = None
    case_summary.evidence_count = len(items)
    case_summary.conflicts_count = 0
    case_summary.decision_status = "Pending"
    case_summary.reliability_pct = None


def render(case_summary: CaseSummary) -> None:
    """Render AI evidence extraction controls and the structured evidence table."""
    st.header("Evidence Analysis")
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    documents: list[ExtractedDocument] = st.session_state.get("documents", [])
    if not documents:
        st.info("No documents loaded yet. Upload files or load a sample case first.")
        st.button(
            "Go to Document Upload",
            on_click=navigate_to,
            args=("Document Upload",),
        )
        return

    if has_configured_api_key():
        st.caption("Extractor Status: **Claude API configured**")
    else:
        st.caption(
            "Extractor Status: **Offline Sample Mode** "
            "(bundled sample cases work without an API key; custom uploads require `ANTHROPIC_API_KEY`)"
        )

    if st.button("Extract Evidence", type="primary"):
        try:
            items, mode = extract_evidence_from_documents(documents)
            apply_extracted_evidence(items, mode, case_summary)
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    if not evidence_items:
        st.info("Click **Extract Evidence** above to structure facts from your loaded documents.")
        return

    mode = st.session_state.get("extraction_mode", "")
    mode_label = "Claude API" if mode == "claude" else "Sample Mode (Offline Fixtures)"
    st.caption(f"Extraction Source: **{mode_label}** | Facts Extracted: **{len(evidence_items)}**")

    doc_options = ["All"] + sorted({item.source_document for item in evidence_items})
    field_options = ["All"] + sorted({item.field for item in evidence_items})
    f1, f2 = st.columns(2)
    selected_doc = f1.selectbox("Filter by Source Document", doc_options, key="ev_doc_filter")
    selected_field = f2.selectbox("Filter by Schema Field", field_options, key="ev_field_filter")

    filtered = [
        item
        for item in evidence_items
        if (selected_doc == "All" or item.source_document == selected_doc)
        and (selected_field == "All" or item.field == selected_field)
    ]
    st.dataframe(pd.DataFrame(evidence_as_records(filtered)), width="stretch", hide_index=True)
