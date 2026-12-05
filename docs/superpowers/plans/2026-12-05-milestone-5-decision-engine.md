# Nirnay — Milestone 5: Rule-Based Decision Engine & Reliability Indicator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a transparent, deterministic rule-based permit decision engine (`APPROVE`, `NEEDS REVIEW`, `INSUFFICIENT EVIDENCE`) with an honest heuristic Evidence Reliability Indicator and wire the `Decision Report` screen.

**Architecture:** `src/models.py` adds `RuleCheck` and `DecisionResult` dataclasses. `src/decision_engine.py` evaluates `AnalysisResult` and `EvidenceItem`s against 6 explicit Community Workshop Permit rules and computes a clamped `0–100%` heuristic reliability indicator with plain-English uncertainty notes and an explicit non-probability disclaimer. `views/decision.py` renders the decision badge, reliability gauge, uncertainty breakdown, rule trace table, and supporting evidence IDs, updating `case_summary.decision_status` and `case_summary.reliability_pct`.

**Architecture Diagram:**

```mermaid
graph TD
    V["views/decision.py (Decision Report UI)"] --> DE["src/decision_engine.py (evaluate_permit_decision)"]
    DE --> R["6 Deterministic Permit Rules"]
    DE --> H["Heuristic Reliability & Uncertainty"]
    DE --> M["src/models.py (RuleCheck, DecisionResult, AnalysisResult)"]
    V --> ST["st.session_state['decision_result'] & case_summary"]
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, Python stdlib (`unittest`, `dataclasses`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) (Sections 3E, 3F, 5, 7 Milestone 5)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- Never let an LLM make the decision; all outcomes come from deterministic Python rules.
- Never present the heuristic reliability percentage as a calibrated statistical probability—always include the explicit disclaimer.
- Keep all Milestones 1–4 tests passing alongside Milestone 5 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **`clean_permit` → `APPROVE`:** All required fields present, `0` conflicts, `35 <= 50` capacity, safety & waiver signed → `APPROVE` with high reliability. Covered in Task 2 & Task 3.
2. **`conflict_permit` unresolved → `NEEDS REVIEW`, resolved → still `NEEDS REVIEW` (capacity `65 > 45`):** Resolving the `event_date` conflict satisfies `RULE-2`, while `RULE-3` (`65 > 45`) still triggers `NEEDS REVIEW` cleanly! Covered in Task 2.
3. **`incomplete_permit` → `INSUFFICIENT EVIDENCE`:** Missing required fields trigger `INSUFFICIENT EVIDENCE` even if other rules aren't violated. Covered in Task 2.
4. **Reliability bounds & disclaimer:** `reliability_pct` is always an `int` in `0..100`, `reliability_label` explicitly states it is a heuristic indicator (not a probability), and uncertainty notes explain every deduction. Covered in Task 2 & Task 3.
5. **Stale decision cleared upstream:** Changing documents, re-extracting evidence, or resolving/re-running conflicts resets `st.session_state["decision_result"] = None`. Covered in Task 3.

---

### Task 1: Decision & Rule Trace Dataclasses (`src/models.py`)

**Files:**
- Modify: `src/models.py`
- Modify: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `RuleCheck` dataclass: `rule_id: str`, `rule_name: str`, `passed: bool`, `detail: str`
  - `DecisionResult` dataclass: `outcome: str`, `explanation: str`, `rule_checks: list[RuleCheck]`, `reliability_pct: int`, `reliability_label: str`, `uncertainty_notes: list[str]`, `supporting_evidence_ids: list[str]`

- [ ] **Step 1: Write failing tests in `tests/test_models.py`**

Add tests verifying `RuleCheck` and `DecisionResult` creation and fields.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ImportError: cannot import name 'DecisionResult' from 'src.models'`.

- [ ] **Step 3: Implement `RuleCheck` and `DecisionResult` in `src/models.py`**

Add both dataclasses to `src/models.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/models.py tests/test_models.py
git commit -m "feat: add RuleCheck and DecisionResult dataclasses"
```

---

### Task 2: Deterministic Decision Engine & Reliability Indicator (`src/decision_engine.py`)

**Files:**
- Create: `src/decision_engine.py`
- Create: `tests/test_decision_engine.py`

**Interfaces:**
- Consumes: `AnalysisResult`, `DecisionResult`, `EvidenceItem`, `RuleCheck`, `PERMIT_SCHEMA_FIELDS` from `src/models.py`
- Produces (in `src/decision_engine.py`):
  - `RELIABILITY_DISCLAIMER: str`
  - `compute_reliability_indicator(analysis: AnalysisResult, docs_count: int) -> tuple[int, list[str]]`
  - `evaluate_permit_decision(analysis: AnalysisResult, evidence_items: list[EvidenceItem], docs_count: int = 1) -> DecisionResult`

- [ ] **Step 1: Write failing tests in `tests/test_decision_engine.py`**

Tests:
- `clean_permit` → `APPROVE`, all rule checks pass, `reliability_pct` in `80..100`
- `conflict_permit` (unresolved) → `NEEDS REVIEW`, `RULE-2` fails, `RULE-3` fails (`65 > 45`)
- `conflict_permit` (after resolving `event_date` conflict) → `RULE-2` passes, `RULE-3` (`65 > 45`) still triggers `NEEDS REVIEW`
- `incomplete_permit` → `INSUFFICIENT EVIDENCE`, `RULE-1` fails
- `amplified_audio=True` + `quiet_hours_compliant=False` → `NEEDS REVIEW` (`RULE-6` fails)
- `compute_reliability_indicator` stays clamped `0..100`, penalizes missing fields & unresolved conflicts, and includes `RELIABILITY_DISCLAIMER` mentioning "not a statistical probability"

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_decision_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.decision_engine'`.

- [ ] **Step 3: Implement `src/decision_engine.py`**

Implement `RELIABILITY_DISCLAIMER`, `compute_reliability_indicator`, and `evaluate_permit_decision`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_decision_engine.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/decision_engine.py tests/test_decision_engine.py
git commit -m "feat: add rule-based decision engine and reliability indicator"
```

---

### Task 3: Wire `views/decision.py`, Upstream Resets, and `app.py`

**Files:**
- Modify: `app.py`
- Modify: `views/upload.py`
- Modify: `views/evidence.py`
- Modify: `views/conflicts.py`
- Modify: `views/decision.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `evaluate_permit_decision` from `src/decision_engine.py`; `AnalysisResult`, `CaseSummary`, `DecisionResult`, `EvidenceItem` from `src/models.py`
- Produces:
  - `app.py`: initializes `st.session_state["decision_result"] = None`
  - `views/upload.py`, `views/evidence.py`, `views/conflicts.py`: reset `st.session_state["decision_result"] = None` on upstream updates
  - `views/decision.py`: `apply_decision_result(decision: DecisionResult, case_summary: CaseSummary) -> None` and `render(case_summary: CaseSummary) -> None`

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- In `tests/test_views.py`: test `apply_decision_result` updates `decision_result`, `case_summary.decision_status`, and `case_summary.reliability_pct`; update `test_stage_views_use_friendly_coming_next_copy` to exclude `"decision"`.
- In `tests/test_app.py`: add an `AppTest` end-to-end test running `clean_permit` through `Document Upload` → `Evidence Analysis` → `Conflict Detection` → `Decision Report`, asserting `case_summary.decision_status == "APPROVE"` and `case_summary.reliability_pct >= 80` with zero exceptions.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL because `apply_decision_result` and live `Decision Report` UI do not exist yet.

- [ ] **Step 3: Update `app.py`, `views/upload.py`, `views/evidence.py`, `views/conflicts.py`, and `views/decision.py`**

Implement `st.session_state["decision_result"]`, upstream resets, and `views/decision.py` (outcome banner, reliability metric + progress + disclaimer, uncertainty notes, rule trace table, supporting evidence).

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py views/upload.py views/evidence.py views/conflicts.py views/decision.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire live Decision Report view with rule trace and reliability"
```
