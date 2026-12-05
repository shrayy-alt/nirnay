# Nirnay — Milestone 6: JSON Audit Trail & SQLite History Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build structured JSON audit record generation, immutable SQLite persistence, one-click audit snapshot saving from `Decision Report`, and an `Audit History` inspector with JSON download.

**Architecture:** `src/audit.py` converts the active case's documents, evidence items, conflicts/resolutions, missing fields, and decision result into a standardized JSON-serializable audit dictionary with UTC timestamp and `audit_id`. `src/database.py` manages SQLite storage (`nirnay_audit.db` by default, parameterized `db_path` for isolated unit tests) with immutable `audit_logs` records. `views/decision.py` adds a `"Save Audit Snapshot"` action, and `views/history.py` lists saved snapshots, displays structured details, and provides a JSON download button.

**Architecture Diagram:**

```mermaid
graph TD
    D["views/decision.py (Save Audit Snapshot)"] --> AU["src/audit.py (build_audit_record)"]
    AU --> DB["src/database.py (save_audit_record, list_audit_records, get_audit_record)"]
    DB --> SQ[("SQLite nirnay_audit.db")]
    H["views/history.py (Inspect & Download JSON)"] --> DB
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, Python stdlib (`sqlite3`, `json`, `datetime`, `uuid`, `unittest`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) (Sections 3G, 7 Milestone 6, 8 Builder Call #3)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- Audit records are **immutable snapshots** (saving creates a new `audit_id`; never mutate old audit logs in place).
- Default SQLite file (`nirnay_audit.db`) is already excluded from Git by `.gitignore` (`*.db`).
- Keep all Milestones 1–5 tests passing alongside Milestone 6 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **All required JSON audit fields present:** `audit_id`, `timestamp`, `case_id`, `scenario_name`, `source_provenance`, `evidence_considered`, `conflicting_evidence`, `human_resolutions`, `missing_information`, `rules_applied`, `decision_generated`, `explanation`, `confidence_indicator`. Covered in Task 1.
2. **Human conflict resolutions preserved in audit JSON:** Both the original conflicting evidence and any reviewer resolution (`chosen_evidence_id`, `resolution_note`) must appear in the JSON snapshot. Covered in Task 1.
3. **SQLite parameterized queries & connection cleanup:** All SQLite operations in `src/database.py` use parameterized queries (`?`) and context-managed connections, tested against temporary DB files so tests never pollute `nirnay_audit.db`. Covered in Task 2.
4. **Immutable audit history:** Calling `save_audit_record` with the same `audit_id` must not overwrite an existing row (use `INSERT` / raise on duplicate, or generate unique `audit_id` per snapshot). Covered in Task 2.
5. **Empty history state in `views/history.py`:** Opening `Audit History` when the database has `0` records must show a friendly empty state without errors. Covered in Task 3.

---

### Task 1: Structured JSON Audit Record Builder (`src/audit.py`)

**Files:**
- Create: `src/audit.py`
- Create: `tests/test_audit.py`

**Interfaces:**
- Consumes: `AnalysisResult`, `CaseSummary`, `DecisionResult`, `EvidenceItem`, `ExtractedDocument` from `src/models.py`
- Produces (in `src/audit.py`):
  - `build_audit_record(case_summary: CaseSummary, documents: list[ExtractedDocument], evidence_items: list[EvidenceItem], analysis: AnalysisResult, decision: DecisionResult, audit_id: str | None = None) -> dict[str, Any]`
  - `audit_record_to_json(record: dict[str, Any]) -> str`

- [ ] **Step 1: Write failing tests in `tests/test_audit.py`**

Verify `build_audit_record` includes every spec-required key, preserves document provenance, captures both `conflicting_evidence` and `human_resolutions`, serializes cleanly via `audit_record_to_json`, and generates a unique `AUD-...` ID + UTC ISO timestamp.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_audit.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.audit'`.

- [ ] **Step 3: Implement `src/audit.py`**

Implement `build_audit_record` and `audit_record_to_json`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_audit.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/audit.py tests/test_audit.py
git commit -m "feat: add structured JSON audit trail builder"
```

---

### Task 2: Immutable SQLite Audit Store (`src/database.py`)

**Files:**
- Create: `src/database.py`
- Create: `tests/test_database.py`

**Interfaces:**
- Produces (in `src/database.py`):
  - `DEFAULT_DB_PATH: Path` (`nirnay_audit.db` in repo root)
  - `init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None`
  - `save_audit_record(record: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> str`
  - `list_audit_records(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]`
  - `get_audit_record(audit_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None`

- [ ] **Step 1: Write failing tests in `tests/test_database.py`**

Using `tempfile.TemporaryDirectory()`:
- `init_db` creates `audit_logs` table idempotently
- `save_audit_record` persists a record and returns its `audit_id`
- `list_audit_records` returns summaries newest-first; `get_audit_record` deserializes the full JSON snapshot accurately and returns `None` for unknown IDs
- Saving a duplicate `audit_id` raises `ValueError` (immutability enforced)

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_database.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.database'`.

- [ ] **Step 3: Implement `src/database.py`**

Implement `init_db`, `save_audit_record`, `list_audit_records`, and `get_audit_record` with `sqlite3.connect` and parameterized queries.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_database.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/database.py tests/test_database.py
git commit -m "feat: add immutable SQLite audit log persistence"
```

---

### Task 3: Wire `"Save Audit Snapshot"` in `views/decision.py` & `views/history.py`

**Files:**
- Modify: `app.py`
- Modify: `views/decision.py`
- Modify: `views/history.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `build_audit_record`, `audit_record_to_json` from `src/audit.py`; `init_db`, `save_audit_record`, `list_audit_records`, `get_audit_record` from `src/database.py`
- Produces:
  - `app.py`: initializes `st.session_state["last_audit_id"] = None`
  - `views/decision.py`: adds `"Save Audit Snapshot"` button saving via `build_audit_record` + `save_audit_record`
  - `views/history.py`: `render(case_summary: CaseSummary, db_path: Path | str = DEFAULT_DB_PATH) -> None` listing saved snapshots, displaying selected audit details, and providing `st.download_button` for JSON export

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- Update `tests/test_views.py`: exclude `"history"` from `test_stage_views_use_friendly_coming_next_copy`.
- Add `AppTest` in `tests/test_app.py`: run `clean_permit` through `Decision Report`, click `"Save Audit Snapshot"` (using a temp DB patched onto `DEFAULT_DB_PATH` or `views.decision.DEFAULT_DB_PATH` / `views.history.DEFAULT_DB_PATH`), switch to `Audit History`, and assert the saved `audit_id` appears with a JSON download button and zero exceptions!

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `"Save Audit Snapshot"` and live `Audit History` UI do not exist yet.

- [ ] **Step 3: Implement `app.py`, `views/decision.py`, and `views/history.py`**

Wire `last_audit_id`, `"Save Audit Snapshot"` button, and live `Audit History` table + detail inspector + `st.download_button`.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py views/decision.py views/history.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire audit snapshot saving and Audit History JSON export"
```
