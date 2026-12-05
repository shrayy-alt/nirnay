# Nirnay — User-Friendly UI & Step Progress Bar (Short Design)

**Date:** 2026-12-05  
**Branch:** `feat/milestone-1-dashboard`  
**Status:** Approved by user  

## Intent & Scope

Make the **Nirnay** Milestone 1 dashboard easier for beginners and hackathon judges to follow by adding a clear progress bar across all workflow steps, guided Previous/Next navigation, and friendlier non-developer UI copy.

## Design

1. **Step Progress & Pipeline Progress (`src/models.py` + `views/common.py`):**
   - Add `PIPELINE_STEPS` (the 9 auditing stages) and helper `completed_pipeline_steps(case_summary: CaseSummary) -> int` plus `format_nav_label(section: str) -> str` (`"1. Home Dashboard"`, …, `"8. Outcome Feedback"`).
   - Render a consistent top progress bar (`st.progress`) and step header (`Step X of 8: <Section>`) across every screen, plus a compact 8-step visual indicator showing current vs. visited/upcoming steps.
   - Show a `Case Pipeline Progress` bar (`0 / 9 stages complete` in Milestone 1) on the Home Dashboard so users can distinguish *where they are in the tour* from *how far the active permit audit has progressed*.
2. **Guided Previous / Next / Start Audit Navigation (`views/common.py`, `views/home.py`, `views/__init__.py`):**
   - Add `← Previous Step` and `Next Step →` buttons at the bottom of screens using Streamlit `on_click` callbacks that update `st.session_state["nav_section"]` before rerun.
   - Add a primary `Start Audit →` button on `Home Dashboard` that jumps directly to `Document Upload`.
3. **Friendlier Copy & Sidebar Polish (`views/*.py`, `app.py`):**
   - Replace `"Planned for Milestone N"` notices with plain-English `"Coming Next"` status cards so the dashboard feels cohesive during demos.
   - Format sidebar navigation items with step numbers (`1. Home Dashboard` … `8. Outcome Feedback`) via `format_func` while keeping `NAV_SECTIONS` keys unchanged.
   - Escape `case_summary.scenario_name` via `html.escape` in `views/home.py`.

## Approaches Considered

- **Walkthrough + Pipeline Progress (Selected):** Shows immediate visual feedback as the user clicks through the 8 screens while also tracking real 9-stage audit completion as later milestones come online.
- **Pipeline-only `st.progress`:** Rejected because it stays at `0%` on every screen during Milestone 1, which feels unresponsive in demos.
- **Sidebar-only radio:** Rejected because first-time users cannot tell at a glance where they are in the auditing sequence or click straight to the next step.
