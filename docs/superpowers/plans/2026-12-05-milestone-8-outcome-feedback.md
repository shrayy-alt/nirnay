# Nirnay — Milestone 8: Outcome Feedback Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable users to record verified post-decision outcomes against saved audit snapshots, compare predicted vs. actual outcomes, categorize failure stages, and visualize reliability statistics in `views/feedback.py`.

**Architecture:** `src/database.py` adds the `outcome_feedback` SQLite table along with `save_feedback()`, `list_feedback()`, and `compute_feedback_stats()`. `views/feedback.py` lets users select any saved `audit_id`, submit the verified actual outcome and failure stage, inspect agreement accuracy metrics and a Plotly breakdown chart, and browse the recorded feedback table.

**Architecture Diagram:**

```mermaid
graph TD
    F["views/feedback.py (Submit Outcome & View Analytics)"] --> DB["src/database.py (save_feedback, list_feedback, compute_feedback_stats)"]
    DB --> SQ[("SQLite nirnay_audit.db: audit_logs + outcome_feedback")]
    F --> PL["Plotly Breakdown Chart"]
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, Plotly `7.2.0`, SQLite (`sqlite3`), Python stdlib (`unittest`, `datetime`, `uuid`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) (Sections 3H & 7 Milestone 8)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- Link every feedback record to an existing immutable `audit_id` in `audit_logs`.
- Use parameterized SQLite queries and context-managed connections.
- Keep all Milestones 1–7 tests passing alongside Milestone 8 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Unknown `audit_id` rejected:** `save_feedback` must raise `ValueError` if `audit_id` does not exist in `audit_logs`. Covered in Task 1.
2. **Mismatch requires failure stage:** If `predicted_outcome != actual_outcome` and `failure_stage == "None (Matched)"`, `save_feedback` must raise `ValueError` so errors are always categorized. Covered in Task 1.
3. **Zero-feedback stats safety:** `compute_feedback_stats` on an empty DB must return `total=0`, `matched=0`, `mismatched=0`, `accuracy_pct=None` without `ZeroDivisionError`. Covered in Task 1.
4. **Empty audit history in `views/feedback.py`:** Opening `Outcome Feedback` with `0` saved audit snapshots must show a friendly empty state without errors. Covered in Task 2.

---

### Task 1: Outcome Feedback SQLite Persistence & Analytics (`src/database.py`)

**Files:**
- Modify: `src/database.py`
- Modify: `tests/test_database.py`

**Interfaces:**
- Produces (in `src/database.py`):
  - `VALID_OUTCOMES: tuple[str, ...]` (`"APPROVE"`, `"NEEDS REVIEW"`, `"INSUFFICIENT EVIDENCE"`)
  - `FAILURE_STAGES: tuple[str, ...]` (`"None (Matched)"`, `"Missing Document"`, `"Extraction Error"`, `"Conflict Resolution"`, `"Rule Gap"`, `"Other"`)
  - `save_feedback(audit_id: str, actual_outcome: str, failure_stage: str, notes: str = "", db_path: Path | str = DEFAULT_DB_PATH) -> str`
  - `list_feedback(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]`
  - `compute_feedback_stats(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]`

- [ ] **Step 1: Write failing tests in `tests/test_database.py`**

Tests:
- `compute_feedback_stats` on empty DB returns `total=0`, `matched=0`, `mismatched=0`, `accuracy_pct=None`
- `save_feedback` rejects unknown `audit_id`, invalid `actual_outcome`, and mismatched outcome with `"None (Matched)"`
- Recording 1 matched + 1 mismatched feedback computes `total=2`, `matched=1`, `mismatched=1`, `accuracy_pct=50.0`, and `failure_counts`

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_database.py -v`
Expected: FAIL with `ImportError` for `save_feedback`.

- [ ] **Step 3: Implement `outcome_feedback` table and helpers in `src/database.py`**

Update `init_db` and add `VALID_OUTCOMES`, `FAILURE_STAGES`, `save_feedback`, `list_feedback`, and `compute_feedback_stats`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_database.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/database.py tests/test_database.py
git commit -m "feat: add outcome_feedback SQLite storage and reliability analytics"
```

---

### Task 2: Wire `views/feedback.py` & End-to-End `AppTest`

**Files:**
- Modify: `views/feedback.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `DEFAULT_DB_PATH`, `FAILURE_STAGES`, `VALID_OUTCOMES`, `compute_feedback_stats`, `list_audit_records`, `list_feedback`, `save_feedback` from `src/database.py`
- Produces: live `views/feedback.py` with feedback form, reliability metrics, Plotly chart, and feedback history table

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- Update `tests/test_views.py`: replace `test_stage_views_use_friendly_coming_next_copy` (since all 8 views are now live!) with `test_all_eight_views_are_live_without_coming_next_placeholders`.
- Add `AppTest` in `tests/test_app.py`: run `clean_permit` → `Save Audit Snapshot` → `Outcome Feedback` → submit verified actual outcome `"NEEDS REVIEW"` with failure stage `"Rule Gap"` → assert `compute_feedback_stats(temp_db)["total"] == 1` and `mismatched == 1` with zero exceptions.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `views/feedback.py` is still the placeholder stage view.

- [ ] **Step 3: Implement `views/feedback.py`**

Implement empty state, feedback submission form, reliability KPIs, Plotly breakdown chart, and feedback table.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add views/feedback.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire live Outcome Feedback view with reliability analytics"
```
