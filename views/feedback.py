"""Outcome Feedback view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Outcome Feedback screen (scheduled for Milestone 8)."""
    render_planned_stage(
        title="Outcome Feedback",
        milestone_label="Planned for Milestone 8",
        summary="Record verified post-decision outcomes and track decision reliability over time.",
        planned_items=[
            "Compare Nirnay's predicted decision against the verified actual outcome.",
            "Tag failure causes (missing document, extraction error, conflict override, or rule gap).",
            "Chart reliability accuracy statistics with Plotly as feedback accumulates.",
        ],
        case_summary=case_summary,
    )
