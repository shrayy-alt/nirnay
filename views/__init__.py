"""View registry and safe page dispatcher for Nirnay."""

from typing import Callable

import streamlit as st

from src.models import CaseSummary
from views import (
    conflicts,
    decision,
    evidence,
    feedback,
    graph,
    history,
    home,
    upload,
)
from views.common import render_step_navigation, render_step_progress

# Maps each NAV_SECTIONS key in exact order to its render(case_summary) function.
VIEW_REGISTRY: dict[str, Callable[[CaseSummary], None]] = {
    "Home Dashboard": home.render,
    "Document Upload": upload.render,
    "Evidence Analysis": evidence.render,
    "Conflict Detection": conflicts.render,
    "Decision Report": decision.render,
    "Evidence Relationship Graph": graph.render,
    "Audit History": history.render,
    "Outcome Feedback": feedback.render,
}


def render_page(page_key: str, case_summary: CaseSummary) -> str:
    """Render the selected dashboard view with top progress and step navigation."""
    target_key = page_key
    if target_key not in VIEW_REGISTRY:
        st.warning(f"Unknown section '{page_key}'. Returning to Home Dashboard.")
        target_key = "Home Dashboard"

    render_step_progress(target_key)
    VIEW_REGISTRY[target_key](case_summary)
    render_step_navigation(target_key)
    return target_key
