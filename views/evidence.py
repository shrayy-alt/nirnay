"""Evidence Analysis view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Evidence Analysis screen."""
    render_planned_stage(
        title="Evidence Analysis",
        milestone_label="Coming Next — Stage 2: Structured Evidence Extraction",
        summary="Extract structured evidence items from uploaded documents using Claude API.",
        planned_items=[
            "Store each fact with Evidence ID, source document, extracted statement, field, value, and page reference.",
            "Validate extracted fields against the Community Workshop Permit schema.",
            "Provide a deterministic sample-mode fallback for bundled offline demo cases.",
        ],
        case_summary=case_summary,
    )
