"""Evidence Relationship Graph view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Evidence Relationship Graph screen (scheduled for Milestone 7)."""
    render_planned_stage(
        title="Evidence Relationship Graph",
        milestone_label="Planned for Milestone 7",
        summary="Visualize links between documents, extracted evidence, permit fields, conflicts, and the final decision.",
        planned_items=[
            "Build the evidence network using NetworkX and render interactively with Plotly.",
            "Distinguish resolved vs. unresolved conflicts visually across source documents.",
        ],
        case_summary=case_summary,
    )
