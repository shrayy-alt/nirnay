"""Conflict Detection view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Conflict & Missing Information Detection screen (scheduled for Milestone 4)."""
    render_planned_stage(
        title="Conflict Detection",
        milestone_label="Planned for Milestone 4",
        summary="Compare extracted facts across documents and surface missing required fields.",
        planned_items=[
            "Highlight contradictory values side-by-side with exact source document and page references.",
            "Allow a reviewer to resolve a conflict by selecting the authoritative source with a justification note.",
            "List required Community Workshop Permit fields missing from the uploaded documents.",
        ],
        case_summary=case_summary,
    )
