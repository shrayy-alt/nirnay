"""Document Upload view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Document Upload screen (scheduled for Milestone 2)."""
    render_planned_stage(
        title="Document Upload",
        milestone_label="Planned for Milestone 2",
        summary="Upload Community Workshop Permit PDF/TXT files or load bundled sample cases.",
        planned_items=[
            "Extract text page-by-page with PyMuPDF and UTF-8 text readers.",
            "Preserve source document name and page number for every extracted passage.",
            "Preview extracted document text before running AI evidence extraction.",
        ],
        case_summary=case_summary,
    )
