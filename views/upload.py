"""Document Upload & Text Extraction view for Nirnay."""

import html

import pandas as pd
import streamlit as st

from src.extractor import SAMPLE_CASES, extract_document, load_sample_case
from src.models import CaseSummary, ExtractedDocument
from views.common import navigate_to

VISIBLE_SAMPLE_CASES: tuple[str, ...] = ("conflict_permit",)

SAMPLE_CARD_META: dict[str, tuple[str, str, str]] = {
    "clean_permit": (
        "✅",
        "Clean Approval — Solar Lantern Workshop",
        "2 matching documents, all safety and capacity checks pass.",
    ),
    "conflict_permit": (
        "⚠️",
        "Conflicting Info — Weekend Pottery Studio",
        "Date mismatch across documents plus attendees exceeding room capacity.",
    ),
    "incomplete_permit": (
        "📄",
        "Missing Info — Community Bike Repair Clinic",
        "Missing headcount, capacity, safety checklist, and waiver.",
    ),
}


def apply_loaded_documents(
    docs: list[ExtractedDocument],
    case_summary: CaseSummary,
) -> None:
    """Store extracted documents and reset downstream audit counts for the new case."""
    st.session_state["documents"] = docs
    st.session_state["evidence_items"] = []
    st.session_state["extraction_mode"] = ""
    st.session_state["analysis_result"] = None
    st.session_state["decision_result"] = None
    case_summary.documents_count = len(docs)
    case_summary.evidence_count = 0
    case_summary.conflicts_count = 0
    case_summary.decision_status = "Pending"
    case_summary.reliability_pct = None


def render(case_summary: CaseSummary) -> None:
    """Render centered PDF/TXT dropzone, sample case option cards, and Continue CTA."""
    st.header("Document Upload")
    st.caption("Upload permit PDF/TXT files or pick a sample Community Workshop Permit case.")

    with st.container(border=True):
        uploaded_files = st.file_uploader(
            "Drop PDF or TXT permit documents here",
            type=["pdf", "txt"],
            accept_multiple_files=True,
            key="permit_file_uploader",
        )
        upload_sig = (
            tuple((f.name, f.size) for f in uploaded_files) if uploaded_files else ()
        )
        should_extract = bool(uploaded_files) and (
            upload_sig != st.session_state.get("_last_uploaded_sig")
            or st.button(
                "Re-extract Uploaded Documents", type="secondary", width="stretch"
            )
        )
        if should_extract:
            extracted: list[ExtractedDocument] = []
            had_error = False
            for idx, uploaded in enumerate(uploaded_files, start=1):
                try:
                    extracted.append(
                        extract_document(
                            uploaded.getvalue(),
                            uploaded.name,
                            doc_id=f"DOC-{idx}",
                        )
                    )
                except ValueError as exc:
                    st.error(str(exc))
                    had_error = True
            if extracted and not had_error:
                st.session_state["selected_sample_key"] = None
                st.session_state["_last_uploaded_sig"] = upload_sig
                apply_loaded_documents(extracted, case_summary)
                st.rerun()
        elif not uploaded_files and st.session_state.get("_last_uploaded_sig"):
            st.session_state["_last_uploaded_sig"] = ()

    st.subheader("Or try the sample case")
    selected_key = st.session_state.get("selected_sample_key")
    for case_key in VISIBLE_SAMPLE_CASES:
        icon, title, subtitle = SAMPLE_CARD_META[case_key]
        is_selected = selected_key == case_key
        card_class = (
            "nirnay-option-card nirnay-option-selected"
            if is_selected
            else "nirnay-option-card"
        )
        st.markdown(
            f'<div class="{card_class}">'
            f"<strong>{icon} {html.escape(title)}</strong><br>"
            f'<span style="font-size:0.9rem; color:#475569;">{html.escape(subtitle)}</span>'
            f"</div>",
            unsafe_allow_html=True,
        )
        btn_label = "Selected ✓" if is_selected else "Use this sample"
        if st.button(btn_label, key=f"sample_btn_{case_key}", width="stretch"):
            try:
                sample_docs = load_sample_case(case_key)
                st.session_state["selected_sample_key"] = case_key
                apply_loaded_documents(sample_docs, case_summary)
                st.rerun()
            except (ValueError, FileNotFoundError) as exc:
                st.error(str(exc))

    documents: list[ExtractedDocument] = st.session_state.get("documents", [])
    if documents:
        with st.expander(f"Preview extracted documents ({len(documents)} loaded)"):
            summary_rows = [
                {
                    "Doc ID": doc.doc_id,
                    "Filename": doc.filename,
                    "Type": doc.file_type.upper(),
                    "Pages": len(doc.pages),
                    "Characters": doc.total_chars,
                }
                for doc in documents
            ]
            st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)
            for doc in documents:
                st.markdown(f"**{doc.doc_id}: `{doc.filename}`**")
                for page in doc.pages:
                    st.caption(f"Source: {doc.filename} — Page {page.page_number}")
                    st.text(page.text or "(blank page)")

    st.button(
        "Continue →",
        key="upload_continue_btn",
        type="primary",
        disabled=(len(documents) == 0),
        on_click=navigate_to,
        args=("Evidence Analysis",),
        width="stretch",
    )
