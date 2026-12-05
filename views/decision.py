"""Decision Report view for Nirnay."""

from src.models import CaseSummary
from views.common import render_planned_stage


def render(case_summary: CaseSummary) -> None:
    """Render the Rule-Based Decision Report screen."""
    render_planned_stage(
        title="Decision Report",
        milestone_label="Coming Next — Stage 4: Transparent Rule Evaluation",
        summary="Evaluate transparent Python permit rules to produce APPROVE, NEEDS REVIEW, or INSUFFICIENT EVIDENCE.",
        planned_items=[
            "Display the step-by-step rule trace and supporting evidence behind the decision.",
            "Compute an Evidence Reliability Indicator (%) from completeness, contradictions, and source coverage.",
            "Explain uncertainty clearly without presenting heuristic scores as statistical probabilities.",
        ],
        case_summary=case_summary,
        note="Heuristic evidence reliability indicator reflects completeness and consistency—never a calibrated probability.",
    )
