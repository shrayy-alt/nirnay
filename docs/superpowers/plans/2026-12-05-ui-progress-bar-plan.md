# Nirnay — User-Friendly UI & Step Progress Bar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a clean step progress bar across all Nirnay screens, guided Previous/Next/Start Audit buttons, numbered sidebar labels, and friendlier demo-ready copy.

**Architecture:** `src/models.py` provides pure-Python navigation/pipeline helpers (`PIPELINE_STEPS`, `get_step_position`, `format_nav_label`, `completed_pipeline_steps`). `views/common.py` renders the shared top walkthrough progress bar and bottom Previous/Next controls using Streamlit `on_click` callbacks on `st.session_state["nav_section"]`, while `views/__init__.py` renders the top progress bar cleanly around every routed view. `views/home.py` adds the 9-stage pipeline progress bar and `Start Audit →` action, and the 7 upcoming views switch to friendlier `"Coming Next"` cards.

**Architecture Diagram:**

```mermaid
graph TD
    A["app.py (Sidebar w/ numbered format_func)"] --> B["views/__init__.py (render_page)"]
    B --> C["views/common.py (render_step_progress + render_step_navigation)"]
    B --> D["views/home.py (Pipeline progress + Start Audit CTA)"]
    B --> E["views/*.py (Coming Next friendly cards)"]
    C --> M["src/models.py (NAV_SECTIONS, PIPELINE_STEPS, helpers)"]
    D --> M
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (`AppTest`), Pandas `3.1.2`, Python stdlib (`unittest`, `html`).

**Spec:** [2026-12-05-ui-progress-bar-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-05-ui-progress-bar-design.md)

## Global Constraints

- Keep UI title **Nirnay** and fictional demo domain **Community Workshop Permit**.
- Keep `NAV_SECTIONS` exact string keys unchanged so existing routing and `VIEW_REGISTRY` remain compatible.
- Modify `st.session_state["nav_section"]` only inside `on_click` callbacks (never mid-script after `st.sidebar.radio` instantiates).
- Run and verify all tests via `python -m unittest discover -s tests -v` with zero Streamlit deprecation warnings.

## Review Focus

1. **Button navigation vs. Streamlit widget state:** Clicking `Next Step →`, `← Previous Step`, or `Start Audit →` must update `st.session_state["nav_section"]` without raising `StreamlitAPIException` for mutating a bound widget key after instantiation. Covered in Task 3.
2. **Boundary steps (`Step 1` and `Step 8`):** On `"Home Dashboard"` (index 0) there is no active Previous action (disabled), and on `"Outcome Feedback"` (index 7) there is no active Next action (disabled). Covered in Task 2 and Task 3.
3. **Unknown page key fallback:** `render_page("Unknown", summary)` must still fall back to `"Home Dashboard"` and show Step 1 of 8 without crashing. Covered in Task 2.
4. **Pipeline progress bounds:** `completed_pipeline_steps(case_summary)` must return an `int` strictly in `0..9` even with arbitrary counts/statuses. Covered in Task 1.
5. **HTML escaping on Home card:** `views/home.py` must escape `case_summary.scenario_name` before rendering inside `unsafe_allow_html=True`. Covered in Task 3.

---

### Task 1: Pipeline & Navigation Progress Helpers (`src/models.py`)

**Files:**
- Modify: `src/models.py`
- Modify: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `PIPELINE_STEPS: tuple[str, ...]` — the 9 auditing workflow stage names in order
  - `get_step_position(page_key: str) -> tuple[int, int]` — returns `(1-based index, total)` for `page_key`, defaulting to `(1, len(NAV_SECTIONS))` if unknown
  - `format_nav_label(page_key: str) -> str` — returns `"<index>. <page_key>"` (e.g. `"1. Home Dashboard"`)
  - `completed_pipeline_steps(case_summary: CaseSummary) -> int` — returns `0..9` based on active case progress (`documents_count > 0` → `>=2`, `evidence_count > 0` → `>=4`, `decision_status != "Pending"` → `>=7`, etc.)

- [ ] **Step 1: Write failing tests in `tests/test_models.py`**

Add tests for `PIPELINE_STEPS` (length `9`), `get_step_position("Document Upload") == (2, 8)`, `get_step_position("Unknown") == (1, 8)`, `format_nav_label("Home Dashboard") == "1. Home Dashboard"`, and `completed_pipeline_steps` returning `0` on default `init_case_summary()` and clamped `<= 9` when populated.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ImportError` for the new symbols.

- [ ] **Step 3: Implement helpers in `src/models.py`**

Add `PIPELINE_STEPS`, `get_step_position`, `format_nav_label`, and `completed_pipeline_steps` to `src/models.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/models.py tests/test_models.py
git commit -m "feat: add step and pipeline progress helpers to models"
```

---

### Task 2: Top Progress Bar, Guided Step Buttons & Friendlier Views (`views/`)

**Files:**
- Modify: `views/common.py`
- Modify: `views/__init__.py`
- Modify: `views/home.py`
- Modify: `views/upload.py`
- Modify: `views/evidence.py`
- Modify: `views/conflicts.py`
- Modify: `views/decision.py`
- Modify: `views/graph.py`
- Modify: `views/history.py`
- Modify: `views/feedback.py`
- Modify: `tests/test_views.py`

**Interfaces:**
- Consumes: `NAV_SECTIONS`, `PIPELINE_STEPS`, `CaseSummary`, `completed_pipeline_steps`, `get_step_position` from `src/models.py`
- Produces (in `views/common.py`):
  - `navigate_to(page_key: str) -> None` — callback setting `st.session_state["nav_section"] = page_key` if valid
  - `render_step_progress(current_page: str) -> None` — renders `Step X of 8: <current_page>`, `st.progress(step / total)`, and compact visual step pills
  - `render_step_navigation(current_page: str) -> None` — renders `← Previous Step` and `Next Step →` buttons with boundary disable states and `on_click=navigate_to`
  - Updated `render_planned_stage(...)` using friendlier `"Coming Next"` wording instead of `"Planned for Milestone N"`
- Produces (in `views/__init__.py`):
  - `render_page(page_key: str, case_summary: CaseSummary) -> str` wraps the view with `render_step_progress(target_key)` at top and `render_step_navigation(target_key)` at bottom

- [ ] **Step 1: Write failing tests in `tests/test_views.py`**

Add tests verifying:
- `render_page` invokes `render_step_progress` and `render_step_navigation` with the resolved `target_key` (including fallback to `"Home Dashboard"` on unknown keys)
- `navigate_to("Document Upload")` sets `st.session_state["nav_section"] == "Document Upload"` and ignores unknown keys
- `views/upload.py`..`views/feedback.py` render `"Coming Next"` instead of `"Planned for Milestone"`

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py -v`
Expected: FAIL because `navigate_to`, `render_step_progress`, `render_step_navigation` do not exist yet.

- [ ] **Step 3: Implement `views/common.py`, `views/__init__.py`, `views/home.py`, and friendly copy in the 7 stage views**

- In `views/common.py`: implement `navigate_to`, `render_step_progress`, `render_step_navigation`, and update `render_planned_stage` to use friendly `"Coming Next"` phrasing.
- In `views/__init__.py`: call `render_step_progress(target_key)` before `VIEW_REGISTRY[target_key](case_summary)` and `render_step_navigation(target_key)` after.
- In `views/home.py`: escape `case_summary.scenario_name` with `html.escape`, add a `"Start Audit →"` primary button (`on_click=navigate_to, args=("Document Upload",)`), and add the 9-step `Case Pipeline Progress` bar (`st.progress(completed / len(PIPELINE_STEPS))`) highlighting completed vs. pending steps.
- Update the 7 view modules (`upload.py`..`feedback.py`) to pass friendly labels like `"Coming Next (Stage 1)"` instead of `"Planned for Milestone N"`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_views.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add views/ tests/test_views.py
git commit -m "feat: add step progress bar, guided navigation buttons, and friendly view copy"
```

---

### Task 3: Sidebar Numbering, Card Styling, and `AppTest` End-to-End Verification (`app.py`)

**Files:**
- Modify: `app.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `format_nav_label`, `completed_pipeline_steps`, `PIPELINE_STEPS` from `src/models.py`
- Produces: Polished sidebar radio with numbered labels (`format_func=format_nav_label`), pipeline progress caption in sidebar, and CSS classes `.nirnay-step-pill`, `.nirnay-step-active`, `.nirnay-step-done`

- [ ] **Step 1: Write failing tests in `tests/test_app.py`**

Add tests using `AppTest.from_file(APP_PATH)`:
- Clicking `"Start Audit →"` on `Home Dashboard` advances `at.session_state["nav_section"]` to `"Document Upload"` with zero exceptions.
- Clicking `"Next Step →"` advances from `"Document Upload"` to `"Evidence Analysis"`, and `"← Previous Step"` returns cleanly to `"Document Upload"`.
- Verifying every section in `NAV_SECTIONS` renders its expected page heading and progress text (`Step X of 8`).

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_app.py -v`
Expected: FAIL because `Start Audit →` / `Next Step →` buttons or step labels are not wired in `app.py` / verified yet (note: if Task 2 already added the buttons, `test_app` fails on missing CSS/sidebar assertions or runs once Task 2 lands—so verify the test fails on missing Task 3 behavior or run Step 1 before finalizing `app.py` sidebar polish; specifically assert `at.sidebar.radio[0].format_func` / numbered sidebar / pipeline caption).

- [ ] **Step 3: Update `app.py` styling and sidebar**

Add `.nirnay-step-pill`, `.nirnay-step-active`, `.nirnay-step-done` neutral CSS in `inject_neutral_styles()`, pass `format_func=format_nav_label` to `st.sidebar.radio`, and show a compact `Pipeline: X / 9 stages` progress indicator in the sidebar.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass with zero warnings).
Run headless `streamlit run app.py --server.headless true --server.port 8599` health check and confirm `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app.py
git commit -m "feat: polish Nirnay sidebar numbering, step styles, and navigation tests"
```
