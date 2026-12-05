"""Audit History view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Audit History screen."""
    render_planned_stage(
        title="Audit History",
        milestone_label="Coming Next — Stage 5: Immutable Audit Trail",
        summary="Browse immutable SQLite audit snapshots and export complete JSON audit records.",
        planned_items=[
            "Inspect evidence considered, source provenance, conflicts, human resolutions, rules applied, and timestamps.",
            "Download structured JSON audit trails for transparent external review.",
        ],
        case_summary=case_summary,
    )
