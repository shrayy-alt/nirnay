# Nirnay — Milestone 4: Conflict Detection, Resolution & Missing Info Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Detect cross-document contradictions and missing required permit fields from extracted `EvidenceItem`s, allow reviewers to resolve conflicts with a justification note, and display everything in `views/conflicts.py`.

**Architecture:** `src/models.py` adds `Conflict` and `AnalysisResult` dataclasses. `src/analyzer.py` implements pure-Python conflict detection, required/conditional missing-field detection, conflict resolution validation, and effective-value computation. `views/conflicts.py` runs analysis on `st.session_state["evidence_items"]`, renders side-by-side competing evidence cards with resolution controls, displays missing required fields, and keeps `case_summary.conflicts_count` synced to unresolved conflicts.

**Architecture Diagram:**

```mermaid
graph TD
    V["views/conflicts.py (Side-by-Side Conflicts & Resolution UI)"] --> AN["src/analyzer.py (analyze_evidence, resolve_conflict)"]
    AN --> M["src/models.py (Conflict, AnalysisResult, PERMIT_SCHEMA_FIELDS)"]
    V --> ST["st.session_state['analysis_result'] & case_summary.conflicts_count"]
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, Python stdlib (`unittest`, `dataclasses`).

**Spec:** [2026-03-12-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) ([2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) — Sections 3C, 3D, 5, 7 Milestone 4)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- `case_summary.conflicts_count` tracks **unresolved** conflicts so resolving a conflict updates the count cleanly.
- Resolving a conflict requires selecting a valid `EvidenceItem` from that conflict and providing a non-empty justification note.
- `quiet_hours_compliant` is only flagged as missing when `amplified_audio` is `True`.
- Keep all Milestones 1–3 tests passing alongside Milestone 4 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Case-insensitive / whitespace-normalized comparison:** Identical values like `"Cedar Community Hall"` and `" cedar community hall "` must NOT be flagged as a conflict, while genuinely different values (`"2026-05-10"` vs `"2026-05-12"`, `True` vs `False`) MUST be flagged. Covered in Task 2.
2. **Conditional `quiet_hours_compliant` requirement:** Must be flagged missing ONLY when `amplified_audio` is `True`, and NOT flagged missing on `clean_permit` or `incomplete_permit` where `amplified_audio` is `False`. Covered in Task 2.
3. **Invalid conflict resolution input:** Calling `resolve_conflict` with an `evidence_id` not in `conflict.items` or a blank `resolution_note` must raise `ValueError`, caught cleanly by `st.error` in `views/conflicts.py`. Covered in Tasks 2 & 3.
4. **Effective values exclude unresolved conflicts:** `compute_effective_values` must omit fields with unresolved conflicts and include the chosen item's value once resolved. Covered in Task 2.
5. **Stale analysis cleared upstream:** Loading new docs (`views/upload.py`) or re-extracting evidence (`views/evidence.py`) must reset `st.session_state["analysis_result"] = None`. Covered in Task 3.

---

### Task 1: Conflict & Analysis Dataclasses (`src/models.py`)

**Files:**
- Modify: `src/models.py`
- Modify: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `Conflict` dataclass: `conflict_id: str`, `field: str`, `items: list[EvidenceItem]`, `resolved: bool = False`, `chosen_evidence_id: str | None = None`, `resolution_note: str = ""`
  - `AnalysisResult` dataclass: `conflicts: list[Conflict]`, `missing_fields: list[str]`, `effective_values: dict[str, str | int | bool]`

- [ ] **Step 1: Write failing tests in `tests/test_models.py`**

Add tests verifying `Conflict` defaults (`resolved=False`, `chosen_evidence_id=None`, `resolution_note=""`) and `AnalysisResult` creation.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ImportError: cannot import name 'Conflict' from 'src.models'`.

- [ ] **Step 3: Implement `Conflict` and `AnalysisResult` in `src/models.py`**

Add both dataclasses to `src/models.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/models.py tests/test_models.py
git commit -m "feat: add Conflict and AnalysisResult dataclasses"
```

---

### Task 2: Conflict Detection, Missing Info & Resolution (`src/analyzer.py`)

**Files:**
- Create: `src/analyzer.py`
- Create: `tests/test_analyzer.py`

**Interfaces:**
- Consumes: `EvidenceItem`, `Conflict`, `AnalysisResult`, `PERMIT_SCHEMA_FIELDS` from `src/models.py`
- Produces (in `src/analyzer.py`):
  - `detect_conflicts(items: list[EvidenceItem]) -> list[Conflict]`
  - `detect_missing_fields(items: list[EvidenceItem]) -> list[str]`
  - `resolve_conflict(conflict: Conflict, chosen_evidence_id: str, resolution_note: str) -> Conflict`
  - `compute_effective_values(items: list[EvidenceItem], conflicts: list[Conflict]) -> dict[str, str | int | bool]`
  - `analyze_evidence(items: list[EvidenceItem]) -> AnalysisResult`

- [ ] **Step 1: Write failing tests in `tests/test_analyzer.py`**

Tests:
- `clean_permit` sample evidence → `0` conflicts, `0` missing fields (including `quiet_hours_compliant` not required when `amplified_audio=False`), populated `effective_values`
- `conflict_permit` sample evidence → `1` conflict on `event_date` (`"2026-05-10"` vs `"2026-05-12"`), `0` missing fields, `event_date` omitted from `effective_values` while unresolved
- `incomplete_permit` sample evidence → `0` conflicts, `missing_fields == ["expected_attendees", "venue_capacity", "safety_checklist_signed", "liability_waiver_acknowledged"]`
- `quiet_hours_compliant` flagged as missing when `amplified_audio=True` and `quiet_hours_compliant` is absent
- String normalization avoids false conflict for `"Cedar Community Hall"` vs `" cedar community hall "`
- `resolve_conflict` validates `chosen_evidence_id` and non-empty `resolution_note` (raises `ValueError` on invalid ID or blank note), marks `resolved=True`, and updates `compute_effective_values`

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_analyzer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.analyzer'`.

- [ ] **Step 3: Implement `src/analyzer.py`**

Implement `detect_conflicts`, `detect_missing_fields`, `resolve_conflict`, `compute_effective_values`, and `analyze_evidence`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_analyzer.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/analyzer.py tests/test_analyzer.py
git commit -m "feat: add conflict detection, resolution, and missing-info analyzer"
```

---

### Task 3: Wire `views/conflicts.py`, `views/evidence.py`, `views/upload.py`, and `app.py`

**Files:**
- Modify: `app.py`
- Modify: `views/upload.py`
- Modify: `views/evidence.py`
- Modify: `views/conflicts.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `analyze_evidence`, `compute_effective_values`, `resolve_conflict` from `src/analyzer.py`; `AnalysisResult`, `CaseSummary`, `EvidenceItem`, `PERMIT_SCHEMA_FIELDS` from `src/models.py`
- Produces:
  - `app.py`: initializes `st.session_state["analysis_result"] = None`
  - `views/upload.py` & `views/evidence.py`: reset `st.session_state["analysis_result"] = None` when upstream docs/evidence change
  - `views/conflicts.py`: `apply_analysis_result(result: AnalysisResult, case_summary: CaseSummary) -> None` and `render(case_summary: CaseSummary) -> None` with side-by-side conflict cards, resolution form, and missing-field checklist

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- In `tests/test_views.py`: test `apply_analysis_result` sets `analysis_result`, counts only unresolved conflicts in `case_summary.conflicts_count`, and resets `decision_status="Pending"`; update `test_stage_views_use_friendly_coming_next_copy` to exclude `"conflicts"`.
- In `tests/test_app.py`: add an `AppTest` end-to-end test loading `conflict_permit`, extracting evidence, navigating to `Conflict Detection`, verifying `1` unresolved conflict is detected, submitting a resolution note + clicking `"Resolve Conflict"`, and asserting `case_summary.conflicts_count == 0` and `analysis_result.conflicts[0].resolved is True`!

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `apply_analysis_result` and live `Conflict Detection` UI do not exist yet.

- [ ] **Step 3: Update `app.py`, `views/upload.py`, `views/evidence.py`, and `views/conflicts.py`**

Implement `st.session_state["analysis_result"]`, upstream resets, and `views/conflicts.py`.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py views/upload.py views/evidence.py views/conflicts.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire live Conflict Detection and resolution UI"
```
