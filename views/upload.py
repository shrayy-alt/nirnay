"""Document Upload & Text Extraction view for Nirnay."""

import pandas as pd
import streamlit as st

from src.extractor import SAMPLE_CASES, extract_document, load_sample_case
from src.models import CaseSummary, ExtractedDocument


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
    """Render PDF/TXT uploaders, sample-case loader, and page-level text previews."""
    st.header("Document Upload")
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    upload_col, sample_col = st.columns(2)

    with upload_col:
        st.subheader("Upload Permit Documents")
        uploaded_files = st.file_uploader(
            "Choose PDF or TXT files",
            type=["pdf", "txt"],
            accept_multiple_files=True,
            key="permit_file_uploader",
        )
        if st.button("Extract Uploaded Documents", type="primary", width="stretch"):
            if not uploaded_files:
                st.warning("Please select at least one .pdf or .txt file first.")
            else:
                extracted: list[ExtractedDocument] = []
                had_error = False
                for idx, uploaded in enumerate(uploaded_files, start=1):
                    try:
                        doc = extract_document(
                            uploaded.getvalue(),
                            uploaded.name,
                            doc_id=f"DOC-{idx}",
                        )
                        extracted.append(doc)
                    except ValueError as exc:
                        st.error(str(exc))
                        had_error = True
                if extracted and not had_error:
                    apply_loaded_documents(extracted, case_summary)
                    st.success(f"Extracted {len(extracted)} document(s).")
                    st.rerun()

    with sample_col:
        st.subheader("Or Load a Sample Case")
        selected_sample = st.selectbox(
            "Fictional Community Workshop Permit cases",
            options=list(SAMPLE_CASES.keys()),
            format_func=lambda key: SAMPLE_CASES[key],
            key="sample_case_selector",
        )
        if st.button("Load Sample Case", width="stretch"):
            try:
                sample_docs = load_sample_case(selected_sample)
                apply_loaded_documents(sample_docs, case_summary)
                st.success(f"Loaded sample case: {SAMPLE_CASES[selected_sample]}")
                st.rerun()
            except (ValueError, FileNotFoundError) as exc:
                st.error(str(exc))

    documents: list[ExtractedDocument] = st.session_state.get("documents", [])
    st.subheader("Loaded Documents & Page Provenance")
    if not documents:
        st.info("No documents loaded yet. Upload PDF/TXT files or load a sample case above.")
        return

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
        with st.expander(f"{doc.doc_id}: {doc.filename} ({len(doc.pages)} page(s))"):
            if doc.total_chars == 0:
                st.warning("No extractable text found in this document.")
            for page in doc.pages:
                st.markdown(f"**Source:** `{doc.filename}` — **Page {page.page_number}**")
                st.text(page.text or "(blank page)")
