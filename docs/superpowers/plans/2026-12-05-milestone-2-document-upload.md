# Nirnay — Milestone 2: Document Upload & Text Extraction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable users to upload PDF/TXT files or load bundled fictional Community Workshop Permit cases, extract text page-by-page with source provenance, and preview extracted passages in the Nirnay dashboard.

**Architecture:** `src/models.py` adds `PageText` and `ExtractedDocument` dataclasses. `src/extractor.py` handles pure-Python UTF-8 `.txt` extraction, `pymupdf` (`fitz`) page-by-page `.pdf` extraction, and bundled sample case loading from `data/sample_docs/`. `views/upload.py` wires `st.file_uploader`, sample-case buttons, document summary metrics, and page-by-page provenance previews into `st.session_state["documents"]` and `case_summary.documents_count`.

**Architecture Diagram:**

```mermaid
graph TD
    U["views/upload.py (Uploader & Sample Loader)"] --> E["src/extractor.py (extract_document, load_sample_case)"]
    E --> P["PyMuPDF (fitz) — PDF Page-by-Page"]
    E --> T["UTF-8 Reader — TXT"]
    E --> S["data/sample_docs/ (3 Fictional Permit Cases)"]
    E --> M["src/models.py (PageText, ExtractedDocument, CaseSummary)"]
    U --> ST["st.session_state['documents'] & case_summary"]
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, PyMuPDF (`pymupdf`), Python stdlib (`unittest`, `dataclasses`, `pathlib`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) (Section 3A, Section 5, Section 7 Milestone 2)

## Global Constraints

- Keep UI title **Nirnay** and use only fictional, low-stakes **Community Workshop Permit** sample cases.
- Preserve `source_document` (filename) and `page_number` (1-based) on every extracted passage.
- Update `requirements.txt` with `pymupdf` and install it cleanly in the active Python environment.
- Handle corrupted PDFs, empty files, and unsupported extensions cleanly with explicit errors/warnings—never crash Streamlit.
- Keep all Milestone 1 tests passing alongside new Milestone 2 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Multi-page PDF provenance:** A 2-page PDF must produce `PageText(page_number=1, ...)` and `PageText(page_number=2, ...)` in order, preserving page boundaries. Covered in Task 2.
2. **Corrupted or non-PDF bytes with `.pdf` extension:** Passing invalid bytes to `extract_document(b"not a pdf", "bad.pdf")` must raise `ValueError` cleanly rather than leaking raw `fitz` exceptions, and `views/upload.py` must catch it with `st.error`. Covered in Tasks 2 & 3.
3. **Empty / whitespace-only files:** Uploading an empty `.txt` or `.pdf` must still return a valid `ExtractedDocument` (or clear warning in UI) without `ZeroDivisionError` or crashes. Covered in Task 2.
4. **Resetting downstream state on new document load:** Loading a new sample case or uploading new files must update `case_summary.documents_count` and reset `evidence_count`, `conflicts_count`, and `decision_status="Pending"` so stale results from a previous case never linger. Covered in Task 3.
5. **UTF-8 decode resilience:** `.txt` files with non-UTF-8 bytes must decode safely using replacement characters instead of raising `UnicodeDecodeError`. Covered in Task 2.

---

### Task 1: Dependency Setup (`pymupdf`) & Document Provenance Models (`src/models.py`)

**Files:**
- Modify: `requirements.txt`
- Modify: `src/models.py`
- Modify: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `PageText` dataclass: `page_number: int`, `text: str`
  - `ExtractedDocument` dataclass: `doc_id: str`, `filename: str`, `file_type: str`, `pages: list[PageText]`, `total_chars: int`

- [ ] **Step 1: Install `pymupdf`, update `requirements.txt`, and write failing model tests**

Run `pip install pymupdf` and check `python -c "import fitz; print(fitz.__doc__[:40])"`.
Uncomment `pymupdf` in `requirements.txt`.
Add tests to `tests/test_models.py` verifying `PageText(page_number=1, text="hello")` and `ExtractedDocument(doc_id="DOC-1", filename="form.pdf", file_type="pdf", pages=[...], total_chars=5)`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ImportError: cannot import name 'PageText' from 'src.models'`.

- [ ] **Step 3: Implement `PageText` and `ExtractedDocument` in `src/models.py`**

Add both dataclasses to `src/models.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt src/models.py tests/test_models.py
git commit -m "feat: add pymupdf dependency and document provenance dataclasses"
```

---

### Task 2: Sample Permit Docs (`data/sample_docs/`) & Extractor (`src/extractor.py`)

**Files:**
- Create: `data/sample_docs/clean_permit/application_form.txt`
- Create: `data/sample_docs/clean_permit/venue_confirmation.txt`
- Create: `data/sample_docs/conflict_permit/application_form.txt`
- Create: `data/sample_docs/conflict_permit/venue_confirmation.txt`
- Create: `data/sample_docs/incomplete_permit/application_form.txt`
- Create: `src/extractor.py`
- Create: `tests/test_extractor.py`

**Interfaces:**
- Consumes: `PageText`, `ExtractedDocument` from `src/models.py`
- Produces (in `src/extractor.py`):
  - `SAMPLE_CASES: dict[str, str]` — maps sample keys (`"clean_permit"`, `"conflict_permit"`, `"incomplete_permit"`) to display labels
  - `extract_txt(raw_bytes: bytes, filename: str, doc_id: str = "DOC-1") -> ExtractedDocument`
  - `extract_pdf(raw_bytes: bytes, filename: str, doc_id: str = "DOC-1") -> ExtractedDocument`
  - `extract_document(raw_bytes: bytes, filename: str, doc_id: str = "DOC-1") -> ExtractedDocument`
  - `load_sample_case(case_key: str) -> list[ExtractedDocument]`

- [ ] **Step 1: Create the 3 fictional sample permit cases under `data/sample_docs/` and write failing tests in `tests/test_extractor.py`**

Tests in `tests/test_extractor.py`:
- `extract_txt` preserves filename, `file_type="txt"`, `page_number=1`, and handles non-UTF-8 bytes safely
- `extract_pdf` (using real 2-page PDF bytes generated in-memory via `fitz.open()`) extracts 2 `PageText` items with `page_number` 1 and 2 and exact text per page
- `extract_document` dispatches `.PDF` / `.txt` case-insensitively, raises `ValueError` on unsupported `.docx`, and raises `ValueError` on corrupted `.pdf` bytes
- `load_sample_case` loads all 3 bundled sample cases (`clean_permit` → 2 docs, `conflict_permit` → 2 docs, `incomplete_permit` → 1 doc) and raises `ValueError` on unknown key

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_extractor.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.extractor'`.

- [ ] **Step 3: Implement `src/extractor.py`**

Implement `SAMPLE_CASES`, `extract_txt`, `extract_pdf`, `extract_document`, and `load_sample_case` cleanly with `fitz.open(stream=raw_bytes, filetype="pdf")`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_extractor.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add data/sample_docs/ src/extractor.py tests/test_extractor.py
git commit -m "feat: add PDF/TXT extractor with provenance and sample permit cases"
```

---

### Task 3: Document Upload & Provenance Preview Screen (`views/upload.py` + `app.py`)

**Files:**
- Modify: `app.py`
- Modify: `views/upload.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `SAMPLE_CASES`, `extract_document`, `load_sample_case` from `src/extractor.py`, `CaseSummary`, `ExtractedDocument` from `src/models.py`
- Produces:
  - `app.py` initializes `st.session_state["documents"] = []` in `init_session_state()`
  - `views/upload.py` exposes `apply_loaded_documents(docs: list[ExtractedDocument], case_summary: CaseSummary) -> None` (updates `st.session_state["documents"]`, `documents_count`, resets downstream `evidence_count=0`, `conflicts_count=0`, `decision_status="Pending"`, `reliability_pct=None`) and `render(case_summary: CaseSummary) -> None` with file uploader, sample-case selector + load button, document summary table, and expandable page-by-page previews

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- In `tests/test_views.py`: test `apply_loaded_documents` updates `documents_count` and resets stale downstream counts/status; update `test_stage_views_use_friendly_coming_next_copy` so `upload` is no longer tested as a placeholder `"Coming Next"` screen (it is now live!).
- In `tests/test_app.py`: add an `AppTest` test navigating to `"Document Upload"`, clicking `"Load Sample Case"`, and asserting `at.session_state["case_summary"].documents_count > 0` and `len(at.session_state["documents"]) > 0` with zero exceptions.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `apply_loaded_documents` and live upload UI do not exist yet.

- [ ] **Step 3: Update `app.py` and implement `views/upload.py`**

- In `app.py`: initialize `st.session_state.setdefault("documents", [])` inside `init_session_state()`.
- In `views/upload.py`: implement `apply_loaded_documents` and `render` with `st.file_uploader(["pdf", "txt"], accept_multiple_files=True)`, sample case dropdown + `"Load Sample Case"` button, graceful `st.error` on invalid files, document metadata `DataFrame`, and `st.expander` page-by-page provenance previews.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py views/upload.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire live Document Upload and page-by-page provenance preview"
```
