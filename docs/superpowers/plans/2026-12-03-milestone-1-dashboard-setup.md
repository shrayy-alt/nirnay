# Nirnay — Milestone 1: Project Structure & Basic Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Initialize a clean, GitHub-ready repository for **Nirnay** and launch a working, modular 8-page Streamlit dashboard tailored to the fictional **Community Workshop Permit** scenario.

**Architecture:** `app.py` is the single Streamlit entry point responsible for page configuration, neutral professional styling, sidebar navigation, and `st.session_state` case initialization. Each of the 8 dashboard screens lives in its own focused module under `views/`, while shared domain schemas and navigation constants live in `src/models.py`, enabling step-by-step feature modules to plug in cleanly in later milestones.

**Architecture Diagram:**

```mermaid
graph TD
    A["app.py (Entry, Theme, Sidebar, Session State)"] --> B["views/__init__.py (VIEW_REGISTRY & render_page)"]
    A --> C["src/models.py (NAV_SECTIONS, PERMIT_SCHEMA_FIELDS, CaseSummary)"]
    B --> V1["views/home.py"]
    B --> V2["views/upload.py"]
    B --> V3["views/evidence.py"]
    B --> V4["views/conflicts.py"]
    B --> V5["views/decision.py"]
    B --> V6["views/graph.py"]
    B --> V7["views/history.py"]
    B --> V8["views/feedback.py"]
    V1 --> C
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0` (including `streamlit.testing.v1.AppTest`), Pandas `3.1.2`, Python stdlib (`unittest`, `dataclasses`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md)

## Global Constraints

- UI title must be **Nirnay** and demo domain must be fictional, low-stakes **Community Workshop Permit** verification (no real financial, medical, legal, or employment decisions).
- Entry command must be `streamlit run app.py`.
- Write clean, modular, beginner-friendly Python code with concise docstrings and comments explaining why.
- Do not implement AI extraction, PDF parsing, SQLite, or NetworkX in Milestone 1; keep `requirements.txt` accurate for currently used packages (`streamlit>=1.67.0`, `pandas>=3.1.2`, `requests>=2.34.2`) with upcoming milestone dependencies noted as comments.
- Keep the repository GitHub-compatible (`.gitignore` excludes `.env`, `*.db`, `__pycache__/`, `.venv/`, `.pytest_cache/`).
- Do not install new packages in Milestone 1; verify all tests using Python stdlib `unittest` (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Package imports on Windows (`app.py` and `tests/`):** Running `python -m unittest` or `streamlit run app.py` from `d:\SpectoV` must import `src.*` and `views.*` without `ModuleNotFoundError`. Covered in Tasks 1–3 tests.
2. **Unknown navigation key passed to `render_page`:** Passing an invalid page name to `views.render_page(page_key, case_summary)` must safely fall back to `"Home Dashboard"` (with a warning banner) instead of raising `KeyError`. Covered in Task 2.
3. **Uninitialized `st.session_state` on first app load:** Opening `app.py` with an empty session must initialize `st.session_state["case_summary"]` to valid zeroed `CaseSummary` defaults without `KeyError` or `AttributeError`. Covered in Task 3.
4. **Switching across all 8 sidebar views:** Selecting every navigation item in `NAV_SECTIONS` must render cleanly in Streamlit `AppTest` with zero uncaught exceptions. Covered in Task 3.
5. **Sensitive / local files excluded from Git:** `.env` and `*.db` must be ignored by `.gitignore` so future Claude API keys and SQLite files cannot accidentally be committed. Covered in Task 1.

---

### Task 1: Project Scaffolding, Git Init, and Core Domain Models

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `requirements.txt`
- Create: `README.md`
- Create: `data/sample_docs/.gitkeep`
- Create: `src/__init__.py`
- Create: `src/models.py`
- Test: `tests/__init__.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces (in `src/models.py`):
  - `NAV_SECTIONS: tuple[str, ...]` — exact 8 UI section names in display order: `("Home Dashboard", "Document Upload", "Evidence Analysis", "Conflict Detection", "Decision Report", "Evidence Relationship Graph", "Audit History", "Outcome Feedback")`
  - `PERMIT_SCHEMA_FIELDS: tuple[dict[str, str | bool], ...]` — the 10 Community Workshop Permit fields (`field`, `type`, `required`, `description`) matching Section 5 of the design doc
  - `CaseSummary` dataclass with fields `case_id: str`, `scenario_name: str`, `documents_count: int`, `evidence_count: int`, `conflicts_count: int`, `decision_status: str`, `reliability_pct: int | None`
  - `init_case_summary() -> CaseSummary`
  - `schema_as_records() -> list[dict[str, str]]` — returns beginner-friendly table rows for the Home Dashboard schema overview

- [ ] **Step 1: Initialize Git repository (if `.git` does not exist) and write the failing test**

Run `git init` in `d:\SpectoV` if `.git` is absent (note: leave `.agents` untracked or check `.gitignore` rules; do not commit `.agents` unless intended — actually let's add `.agents/`? Wait: `.agents/plugins/superpowers` was cloned here by the user; keeping `.agents/` ignored in `.gitignore` or leaving it out of commits keeps the repo clean, let's check or ask? Wait: adding `.env`, `*.db`, `__pycache__/`, `.venv/` to `.gitignore` is required; let's NOT hide `.agents/` silently if the user expects it, or actually `.agents/` has its own nested `.git` repo! In Git, a nested repo inside `.agents/plugins/superpowers` causes warnings if added blindly, so ignoring `.agents/` or only staging our project files explicitly is clean and safe—let's ignore `.agents/`? Wait: let's keep `.gitignore` standard for Python/Streamlit and only stage project files explicitly in commits, or ignore `.agents/` in `.gitignore`? Standard `.gitignore` shouldn't surprise anyone, and staging explicit paths `git add .gitignore ...` avoids touching `.agents`).

Create `tests/__init__.py` (empty) and `tests/test_models.py`:

```python
import unittest
from pathlib import Path
from src.models import (
    CaseSummary,
    NAV_SECTIONS,
    PERMIT_SCHEMA_FIELDS,
    init_case_summary,
    schema_as_records,
)


class TestModels(unittest.TestCase):
    def test_nav_sections_match_eight_required_screens(self) -> None:
        self.assertEqual(
            NAV_SECTIONS,
            (
                "Home Dashboard",
                "Document Upload",
                "Evidence Analysis",
                "Conflict Detection",
                "Decision Report",
                "Evidence Relationship Graph",
                "Audit History",
                "Outcome Feedback",
            ),
        )

    def test_permit_schema_contains_all_spec_fields(self) -> None:
        field_names = [item["field"] for item in PERMIT_SCHEMA_FIELDS]
        self.assertEqual(
            field_names,
            [
                "applicant_name",
                "workshop_title",
                "event_date",
                "venue_name",
                "expected_attendees",
                "venue_capacity",
                "safety_checklist_signed",
                "amplified_audio",
                "quiet_hours_compliant",
                "liability_waiver_acknowledged",
            ],
        )

    def test_init_case_summary_defaults(self) -> None:
        summary = init_case_summary()
        self.assertIsInstance(summary, CaseSummary)
        self.assertEqual(summary.scenario_name, "Community Workshop Permit")
        self.assertEqual(summary.documents_count, 0)
        self.assertEqual(summary.evidence_count, 0)
        self.assertEqual(summary.conflicts_count, 0)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_schema_as_records_formats_rows_for_display(self) -> None:
        rows = schema_as_records()
        self.assertEqual(len(rows), 10)
        self.assertEqual(set(rows[0].keys()), {"Field", "Type", "Required", "Description"})

    def test_gitignore_excludes_secrets_and_local_databases(self) -> None:
        gitignore_text = Path(".gitignore").read_text(encoding="utf-8")
        for pattern in [".env", "*.db", "__pycache__/", ".venv/"]:
            self.assertIn(pattern, gitignore_text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src'` (or missing `.gitignore`).

- [ ] **Step 3: Create scaffolding files and `src/models.py`**

Create:
- `.gitignore` excluding `.env`, `*.db`, `*.sqlite3`, `__pycache__/`, `*.pyc`, `.venv/`, `venv/`, `.pytest_cache/`, `.streamlit/secrets.toml`
- `.env.example` with `ANTHROPIC_API_KEY=your-claude-api-key-here`
- `requirements.txt` with `streamlit>=1.67.0`, `pandas>=3.1.2`, `requests>=2.34.2`, and commented lines for Milestone 2+ (`pymupdf`, `anthropic`, `python-dotenv`, `plotly`, `networkx`)
- `README.md` explaining Nirnay, the Community Workshop Permit demo scenario, folder layout, and how to run `streamlit run app.py` and `python -m unittest discover -s tests -v`
- `data/sample_docs/.gitkeep`
- `src/__init__.py`
- `src/models.py` implementing `NAV_SECTIONS`, `PERMIT_SCHEMA_FIELDS`, `CaseSummary`, `init_case_summary() -> CaseSummary`, and `schema_as_records() -> list[dict[str, str]]`

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_models.py -v`
Expected: PASS (5 tests OK).

- [ ] **Step 5: Commit**

```bash
git add .gitignore .env.example requirements.txt README.md data/sample_docs/.gitkeep src/__init__.py src/models.py tests/__init__.py tests/test_models.py docs/superpowers/specs/2026-12-03-nirnay-design.md docs/superpowers/plans/2026-12-03-milestone-1-dashboard-setup.md
git commit -m "chore: scaffold Nirnay project structure and core permit models"
```

---

### Task 2: Modular 8-View UI Package (`views/`)

**Files:**
- Create: `views/__init__.py`
- Create: `views/home.py`
- Create: `views/upload.py`
- Create: `views/evidence.py`
- Create: `views/conflicts.py`
- Create: `views/decision.py`
- Create: `views/graph.py`
- Create: `views/history.py`
- Create: `views/feedback.py`
- Test: `tests/test_views.py`

**Interfaces:**
- Consumes: `NAV_SECTIONS`, `CaseSummary`, `schema_as_records` from `src/models.py`
- Produces:
  - In `views/__init__.py`: `VIEW_REGISTRY: dict[str, Callable[[CaseSummary], None]]` mapping every entry of `NAV_SECTIONS` to its `render(case_summary: CaseSummary) -> None` function
  - `render_page(page_key: str, case_summary: CaseSummary) -> str` — renders the requested view (falling back to `"Home Dashboard"` with `st.warning(...)` if `page_key` is unknown) and returns the actual rendered page key for testability
  - Each `views/<name>.py` exposes `render(case_summary: CaseSummary) -> None`

- [ ] **Step 1: Write the failing test**

Create `tests/test_views.py`:

```python
import unittest
from unittest.mock import patch
from src.models import NAV_SECTIONS, init_case_summary
from views import VIEW_REGISTRY, render_page


class TestViewsRegistry(unittest.TestCase):
    def test_view_registry_covers_all_nav_sections_in_order(self) -> None:
        self.assertEqual(tuple(VIEW_REGISTRY.keys()), NAV_SECTIONS)
        for key, fn in VIEW_REGISTRY.items():
            self.assertTrue(callable(fn), f"View for {key} must be callable")

    def test_unknown_page_key_falls_back_to_home_dashboard(self) -> None:
        summary = init_case_summary()
        with patch("views.st.warning") as mock_warn, patch.dict(
            VIEW_REGISTRY, {"Home Dashboard": lambda s: None}
        ):
            rendered_key = render_page("Nonexistent Page", summary)
        self.assertEqual(rendered_key, "Home Dashboard")
        mock_warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_views.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'views'`.

- [ ] **Step 3: Implement `views/__init__.py` and the 8 view modules**

- `views/home.py`: Renders the **Nirnay** Home Dashboard:
  - Subtitle explaining the Community Workshop Permit auditing demo and TrustChain AI goal (explainable, traceable, accountable decisions).
  - 4 clean KPI cards (`Documents`, `Evidence Items`, `Conflicts`, `Decision Status`) populated from `case_summary`.
  - Visual 9-step workflow strip (`Document Upload` → `Text Extraction` → `AI Evidence Extraction` → `Evidence Validation` → `Conflict & Missing Info` → `Rule-Based Decision` → `Confidence & Uncertainty` → `Audit Trail` → `Outcome Feedback`).
  - `pandas.DataFrame` table of the 10 Community Workshop Permit schema fields via `schema_as_records()`.
- `views/upload.py`, `views/evidence.py`, `views/conflicts.py`, `views/decision.py`, `views/graph.py`, `views/history.py`, `views/feedback.py`:
  - Each renders a clean page header, a plain-English summary of what the screen will do in the TrustChain workflow (including conflict resolution in `conflicts.py`, heuristic reliability disclaimer in `decision.py`, immutable JSON export in `history.py`), and a Milestone roadmap status card so every tab is informative and demo-ready in Milestone 1 without premature AI logic.
- `views/__init__.py`: Defines `VIEW_REGISTRY` and `render_page(page_key: str, case_summary: CaseSummary) -> str`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_views.py -v`
Expected: PASS (2 tests OK).

- [ ] **Step 5: Commit**

```bash
git add views/ tests/test_views.py
git commit -m "feat: add modular 8-screen Streamlit views for Nirnay"
```

---

### Task 3: Main Streamlit Shell (`app.py`), Neutral Styling, and AppTest Smoke Verification

**Files:**
- Create: `app.py`
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `NAV_SECTIONS`, `init_case_summary` from `src/models.py`, and `render_page` from `views/__init__.py`
- Produces: `app.py` runnable directly via `streamlit run app.py` with `st.session_state["case_summary"]` initialized automatically and sidebar radio key `"nav_section"`

- [ ] **Step 1: Write the failing test**

Create `tests/test_app.py` using `streamlit.testing.v1.AppTest`:

```python
import unittest
from streamlit.testing.v1 import AppTest
from src.models import NAV_SECTIONS


class TestNirnayApp(unittest.TestCase):
    def test_app_boots_with_title_and_default_session_state(self) -> None:
        at = AppTest.from_file("app.py").run()
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertIn("case_summary", at.session_state)
        self.assertEqual(at.session_state["case_summary"].scenario_name, "Community Workshop Permit")
        titles = [el.value for el in at.title]
        self.assertTrue(any("Nirnay" in t for t in titles))

    def test_switching_all_eight_navigation_pages_renders_cleanly(self) -> None:
        at = AppTest.from_file("app.py").run()
        for section in NAV_SECTIONS:
            at.sidebar.radio[0].set_value(section).run()
            self.assertFalse(
                at.exception,
                f"Exception when switching to {section}: {at.exception}",
            )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_app.py -v`
Expected: FAIL because `app.py` does not exist yet.

- [ ] **Step 3: Implement `app.py`**

Implement `app.py` with:
- `st.set_page_config(page_title="Nirnay", page_icon="⚖️", layout="wide", initial_sidebar_state="expanded")`
- Clean, minimal neutral CSS (`inject_neutral_styles()`) that respects both light and dark Streamlit themes using subtle borders, rounded cards, and neutral slate accents.
- `init_session_state()` ensuring `st.session_state["case_summary"]` is initialized via `init_case_summary()`.
- Sidebar branding (`Nirnay` + subtitle `Evidence Verification & Decision Auditing`), active scenario badge (`Community Workshop Permit`), `st.sidebar.radio("Navigation", NAV_SECTIONS, key="nav_section")`, and compact case status metrics in the sidebar.
- Call `render_page(selected_page, st.session_state["case_summary"])`.

- [ ] **Step 4: Run full test suite and live Streamlit startup check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests across `test_models.py`, `test_views.py`, `test_app.py` pass).

Also run a quick live server smoke check on `streamlit run app.py --server.headless true --server.port 8599` (check HTTP 200 on `http://localhost:8599/_stcore/health`, then stop cleanly) to confirm `streamlit run app.py` works end-to-end.

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app.py
git commit -m "feat: add Nirnay Streamlit entry point and end-to-end AppTest suite"
```

---

## Self-Review Check

- **Spec coverage:** Matches Milestone 1 scope from `docs/superpowers/specs/2026-12-03-nirnay-design.md` (structure, `Nirnay` title, Community Workshop Permit domain schema, 8 screens, neutral styling, `streamlit run app.py`, `requirements.txt`, `.gitignore`, `README.md`).
- **Type & signature consistency:** `NAV_SECTIONS`, `PERMIT_SCHEMA_FIELDS`, `CaseSummary`, `init_case_summary()`, `schema_as_records()`, `VIEW_REGISTRY`, `render_page()`, and `st.session_state["case_summary"]` match identically across Tasks 1, 2, and 3.
- **No missing dependencies:** All Milestone 1 code and tests rely only on `streamlit` (`1.67.0`), `pandas` (`3.1.2`), and Python `3.13.7` stdlib (`unittest`, `dataclasses`).
