# Nirnay — Milestone 3: AI Evidence Extraction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract structured `EvidenceItem` records with exact quotes and page provenance from loaded documents using Claude API (`anthropic`), with a deterministic fixture-backed fallback for bundled `data/sample_docs/` cases, and display them in `views/evidence.py`.

**Architecture:** `src/models.py` adds `EvidenceItem` and `evidence_as_records()`. `src/ai_extractor.py` loads `.env` via `python-dotenv`, calls Claude (`anthropic.Anthropic`) when `ANTHROPIC_API_KEY` is configured (or an injected test client is passed), validates/normalizes extracted values against `PERMIT_SCHEMA_FIELDS`, and falls back deterministically for bundled `data/sample_docs/` cases when offline. `views/evidence.py` triggers extraction, stores results in `st.session_state["evidence_items"]`, updates `case_summary.evidence_count`, and renders a filterable evidence table.

**Architecture Diagram:**

```mermaid
graph TD
    V["views/evidence.py (Extract Evidence & Table)"] --> AI["src/ai_extractor.py (extract_evidence_from_documents)"]
    AI -->|API key set| CL["Anthropic Claude API"]
    AI -->|No key + sample docs| FB["Deterministic Sample Fixtures"]
    AI -->|No key + custom docs| ERR["Clear ValueError Prompt"]
    AI --> M["src/models.py (EvidenceItem, PERMIT_SCHEMA_FIELDS)"]
    V --> ST["st.session_state['evidence_items'] & case_summary"]
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, `anthropic`, `python-dotenv`, Python stdlib (`unittest`, `dataclasses`, `json`, `os`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-03-12-nirnay-design.md) ([actual spec](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) — Section 3B, Section 5, Section 7 Milestone 3, Section 8 Builder Call #2)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- Preserve `source_document`, `page_number`, `extracted_statement`, `field`, `value`, `evidence_id`, and `source_reference` on every `EvidenceItem`.
- Bundled `data/sample_docs/` fixtures work deterministically without an API key; custom uploaded files require `ANTHROPIC_API_KEY` (per Design Call #2).
- Never commit `.env` or real API keys; ignore placeholder `"your-claude-api-key-here"` when checking for an active key.
- Keep all Milestone 1 & 2 tests passing alongside Milestone 3 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Placeholder `.env` key treated as absent:** If `ANTHROPIC_API_KEY="your-claude-api-key-here"` or `""`, the extractor must treat it as unconfigured rather than sending an invalid auth request. Covered in Task 2.
2. **Custom upload without API key:** Calling `extract_evidence_from_documents` on non-sample documents without `ANTHROPIC_API_KEY` must raise `ValueError` with a clear message, caught cleanly by `st.error` in `views/evidence.py`. Covered in Tasks 2 & 3.
3. **Malformed JSON or markdown-fenced JSON from Claude:** `parse_claude_response` must strip ```json fences cleanly and raise `ValueError` on invalid JSON or unknown schema fields rather than crashing. Covered in Task 2.
4. **Type normalization:** Numeric fields (`expected_attendees`, `venue_capacity`) normalize to `int`, and boolean fields (`safety_checklist_signed`, `amplified_audio`, `quiet_hours_compliant`, `liability_waiver_acknowledged`) normalize to `bool` (`"yes"`/`"true"` → `True`, `"no"`/`"false"` → `False`). Covered in Task 2.
5. **Stale evidence cleared on new document upload:** Loading new documents in `views/upload.py` must clear `st.session_state["evidence_items"]` and `st.session_state["extraction_mode"]`. Covered in Task 3.

---

### Task 1: `anthropic` & `python-dotenv` Setup and `EvidenceItem` Model (`src/models.py`)

**Files:**
- Modify: `requirements.txt`
- Modify: `src/models.py`
- Modify: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `EvidenceItem` dataclass: `evidence_id: str`, `source_document: str`, `page_number: int`, `extracted_statement: str`, `field: str`, `value: str | int | bool`, `source_reference: str`
  - `evidence_as_records(items: list[EvidenceItem]) -> list[dict[str, str]]`

- [ ] **Step 1: Install `anthropic` and `python-dotenv`, update `requirements.txt`, and write failing tests in `tests/test_models.py`**

Run `pip install anthropic python-dotenv` and uncomment both in `requirements.txt`.
Add tests in `tests/test_models.py` for `EvidenceItem` creation and `evidence_as_records()`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ImportError: cannot import name 'EvidenceItem' from 'src.models'`.

- [ ] **Step 3: Implement `EvidenceItem` and `evidence_as_records` in `src/models.py`**

Add `EvidenceItem` and `evidence_as_records()` to `src/models.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt src/models.py tests/test_models.py
git commit -m "feat: add anthropic, python-dotenv, and EvidenceItem dataclass"
```

---

### Task 2: AI Evidence Extractor & Offline Sample Fallback (`src/ai_extractor.py`)

**Files:**
- Create: `src/ai_extractor.py`
- Create: `tests/test_ai_extractor.py`

**Interfaces:**
- Consumes: `ExtractedDocument`, `EvidenceItem`, `PERMIT_SCHEMA_FIELDS` from `src/models.py`
- Produces (in `src/ai_extractor.py`):
  - `has_configured_api_key(api_key: str | None = None) -> bool`
  - `parse_claude_response(raw_text: str, doc: ExtractedDocument, start_index: int = 1) -> list[EvidenceItem]`
  - `extract_evidence_from_documents(docs: list[ExtractedDocument], api_key: str | None = None, client: Any | None = None) -> tuple[list[EvidenceItem], str]`

- [ ] **Step 1: Write failing tests in `tests/test_ai_extractor.py`**

Tests:
- `has_configured_api_key` returns `False` for `None`, `""`, and `"your-claude-api-key-here"`, and `True` for a real key string
- `parse_claude_response` parses ```json fenced arrays, normalizes `int` (`"35"` → `35`) and `bool` (`"yes"` → `True`, `"no"` → `False`), skips unknown fields, assigns `EV-1`, `EV-2`, ..., and raises `ValueError` on invalid JSON
- `extract_evidence_from_documents` with a fake injected Claude client returns parsed `EvidenceItem`s and `"claude"` mode
- `extract_evidence_from_documents` with no API key on bundled `clean_permit`, `conflict_permit`, and `incomplete_permit` docs returns deterministic `EvidenceItem`s with exact provenance and `"sample_fallback"` mode
- `extract_evidence_from_documents` with no API key on custom non-sample docs raises `ValueError`

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_ai_extractor.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.ai_extractor'`.

- [ ] **Step 3: Implement `src/ai_extractor.py`**

Implement `has_configured_api_key`, `parse_claude_response`, `_extract_sample_fallback`, and `extract_evidence_from_documents` using `anthropic.Anthropic` and `dotenv.load_dotenv()`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_ai_extractor.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/ai_extractor.py tests/test_ai_extractor.py
git commit -m "feat: add Claude API evidence extractor and sample-mode fallback"
```

---

### Task 3: Wire `views/evidence.py`, `views/upload.py`, and `app.py`

**Files:**
- Modify: `app.py`
- Modify: `views/upload.py`
- Modify: `views/evidence.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `extract_evidence_from_documents`, `has_configured_api_key` from `src/ai_extractor.py`; `CaseSummary`, `EvidenceItem`, `evidence_as_records` from `src/models.py`
- Produces:
  - `app.py`: initializes `st.session_state["evidence_items"] = []` and `st.session_state["extraction_mode"] = ""`
  - `views/upload.py`: `apply_loaded_documents` also clears `evidence_items` and `extraction_mode`
  - `views/evidence.py`: `apply_extracted_evidence(items: list[EvidenceItem], mode: str, case_summary: CaseSummary) -> None` and `render(case_summary: CaseSummary) -> None`

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- In `tests/test_views.py`: test `apply_extracted_evidence` updates `evidence_items`, `extraction_mode`, `evidence_count`, and resets `conflicts_count=0`, `decision_status="Pending"`, `reliability_pct=None`; update `test_stage_views_use_friendly_coming_next_copy` to exclude `"evidence"` (now live); verify `apply_loaded_documents` clears `evidence_items`.
- In `tests/test_app.py`: add an `AppTest` end-to-end test loading `clean_permit` on `Document Upload`, switching to `Evidence Analysis`, clicking `"Extract Evidence"`, and asserting `len(at.session_state["evidence_items"]) > 0` and `at.session_state["case_summary"].evidence_count > 0` with zero exceptions.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `apply_extracted_evidence` and live `Evidence Analysis` UI do not exist yet.

- [ ] **Step 3: Update `app.py`, `views/upload.py`, and `views/evidence.py`**

Implement `st.session_state` initialization, `apply_loaded_documents` clearing `evidence_items`, and `views/evidence.py` with `"Extract Evidence"` button, API/sample mode badge, filterable `DataFrame`, and clear empty/error states.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py views/upload.py views/evidence.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire live Evidence Analysis view with Claude and sample extraction"
```
