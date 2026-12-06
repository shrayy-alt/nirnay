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
    """Render simplified evidence extraction summary card and Continue CTA."""
    st.header("Evidence Analysis")
    st.caption("Structure key facts and exact page references from your documents.")

    documents: list[ExtractedDocument] = st.session_state.get("documents", [])
    if not documents:
        st.info("No documents loaded yet. Upload files or choose a sample case first.")
        st.button(
            "← Back to Document Upload",
            on_click=navigate_to,
            args=("Document Upload",),
            width="stretch",
        )
        return

    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    if not evidence_items:
        blank_docs = [doc.filename for doc in documents if doc.total_chars == 0]
        if blank_docs:
            st.warning(
                "No selectable text was found in: "
                + ", ".join(f"`{name}`" for name in blank_docs)
                + ". Scanned/image-only PDFs cannot be read without OCR."
            )
        if st.button("Extract Evidence", type="primary", width="stretch"):
            try:
                with st.spinner("Extracting evidence from documents..."):
                    items, mode = extract_evidence_from_documents(documents)
                apply_extracted_evidence(items, mode, case_summary)
                if items:
                    st.rerun()
                st.warning(
                    "No Community Workshop Permit evidence fields were found in the uploaded document(s). "
                    "Make sure the file contains readable permit details (applicant, workshop title, date, venue, attendees, capacity, safety checklist, or waiver)."
                )
            except ValueError as exc:
                st.error(str(exc))
        mode_hint = (
            "Claude API configured"
            if has_configured_api_key()
            else "Offline Sample Mode active for bundled cases"
        )
        st.caption(mode_hint)
        return

    mode = st.session_state.get("extraction_mode", "")
    mode_label = "Claude API" if mode == "claude" else "Offline Sample Mode"
    st.markdown(
        f"""
        <div class="nirnay-card">
            <div style="font-size:1.5rem; font-weight:700;">
                {len(evidence_items)} facts extracted
            </div>
            <div class="nirnay-muted" style="font-size:0.92rem; margin-top:0.25rem;">
                Extracted from {len(documents)} document(s) using {mode_label}.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.button(
        "Continue →",
        key="evidence_continue_btn",
        type="primary",
        on_click=navigate_to,
        args=("Conflict Detection",),
        width="stretch",
    )

    with st.expander("Inspect individual extracted evidence items"):
        doc_options = ["All"] + sorted({item.source_document for item in evidence_items})
        field_options = ["All"] + sorted({item.field for item in evidence_items})
        f1, f2 = st.columns(2)
        selected_doc = f1.selectbox("Source Document", doc_options, key="ev_doc_filter")
        selected_field = f2.selectbox("Schema Field", field_options, key="ev_field_filter")

        filtered = [
            item
            for item in evidence_items
            if (selected_doc == "All" or item.source_document == selected_doc)
            and (selected_field == "All" or item.field == selected_field)
        ]
        st.dataframe(pd.DataFrame(evidence_as_records(filtered)), width="stretch", hide_index=True)

        if st.button("Re-extract Evidence", width="stretch"):
            try:
                items, new_mode = extract_evidence_from_documents(documents)
                apply_extracted_evidence(items, new_mode, case_summary)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
