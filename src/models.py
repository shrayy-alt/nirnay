"""Shared constants, permit schema definitions, and case summary models for Nirnay."""

from dataclasses import dataclass

# Ordered navigation labels shown in the Streamlit sidebar.
NAV_SECTIONS: tuple[str, ...] = (
    "Home Dashboard",
    "Document Upload",
    "Evidence Analysis",
    "Conflict Detection",
    "Decision Report",
    "Evidence Relationship Graph",
    "Audit History",
    "Outcome Feedback",
)

# Ordered 9-stage auditing pipeline shown in workflow progress indicators.
PIPELINE_STEPS: tuple[str, ...] = (
    "Document Upload",
    "Text Extraction",
    "AI Evidence Extraction",
    "Evidence Validation",
    "Conflict & Missing Info",
    "Rule-Based Decision",
    "Confidence & Uncertainty",
    "Audit Trail",
    "Outcome Feedback",
)

# Canonical fields audited for each fictional Community Workshop Permit case.
PERMIT_SCHEMA_FIELDS: tuple[dict[str, str | bool], ...] = (
    {
        "field": "applicant_name",
        "type": "str",
        "required": "Yes",
        "description": "Organizer or workshop host full name.",
    },
    {
        "field": "workshop_title",
        "type": "str",
        "required": "Yes",
        "description": "Title and topic of the community workshop.",
    },
    {
        "field": "event_date",
        "type": "str (YYYY-MM-DD)",
        "required": "Yes",
        "description": "Proposed date for the workshop.",
    },
    {
        "field": "venue_name",
        "type": "str",
        "required": "Yes",
        "description": "Community center, hall, or park name.",
    },
    {
        "field": "expected_attendees",
        "type": "int",
        "required": "Yes",
        "description": "Estimated number of workshop participants.",
    },
    {
        "field": "venue_capacity",
        "type": "int",
        "required": "Yes",
        "description": "Maximum allowed occupancy for the venue.",
    },
    {
        "field": "safety_checklist_signed",
        "type": "bool",
        "required": "Yes",
        "description": "Whether fire-exit and first-aid checklist is signed.",
    },
    {
        "field": "amplified_audio",
        "type": "bool",
        "required": "No",
        "description": "Whether microphones or amplified sound are requested.",
    },
    {
        "field": "quiet_hours_compliant",
        "type": "bool",
        "required": "Conditional (if amplified_audio=True)",
        "description": "Confirms amplified audio ends within community quiet hours.",
    },
    {
        "field": "liability_waiver_acknowledged",
        "type": "bool",
        "required": "Yes",
        "description": "Whether community space usage rules are acknowledged.",
    },
)


@dataclass
class PageText:
    """Extracted text from a single document page with 1-based page provenance."""

    page_number: int
    text: str


@dataclass
class ExtractedDocument:
    """Structured document representation preserving source filename and page texts."""

    doc_id: str
    filename: str
    file_type: str
    pages: list[PageText]
    total_chars: int


@dataclass
class EvidenceItem:
    """Structured fact extracted from a document with exact source provenance."""

    evidence_id: str
    source_document: str
    page_number: int
    extracted_statement: str
    field: str
    value: str | int | bool
    source_reference: str


@dataclass
class Conflict:
    """Cross-document contradiction for a single permit field, with optional resolution."""

    conflict_id: str
    field: str
    items: list[EvidenceItem]
    resolved: bool = False
    chosen_evidence_id: str | None = None
    resolution_note: str = ""


@dataclass
class AnalysisResult:
    """Combined conflict detection, missing-field, and effective-value output."""

    conflicts: list[Conflict]
    missing_fields: list[str]
    effective_values: dict[str, str | int | bool]


@dataclass
class RuleCheck:
    """Single deterministic rule evaluation result for auditability."""

    rule_id: str
    rule_name: str
    passed: bool
    detail: str


@dataclass
class DecisionResult:
    """Transparent permit decision with rule trace and heuristic reliability."""

    outcome: str
    explanation: str
    rule_checks: list[RuleCheck]
    reliability_pct: int
    reliability_label: str
    uncertainty_notes: list[str]
    supporting_evidence_ids: list[str]


@dataclass
class CaseSummary:
    """Lightweight summary of the active permit audit case stored in session state."""

    case_id: str
    scenario_name: str
    documents_count: int
    evidence_count: int
    conflicts_count: int
    decision_status: str
    reliability_pct: int | None


def init_case_summary() -> CaseSummary:
    """Create a clean default CaseSummary when a Streamlit session starts."""
    return CaseSummary(
        case_id="CASE-001",
        scenario_name="Community Workshop Permit",
        documents_count=0,
        evidence_count=0,
        conflicts_count=0,
        decision_status="Pending",
        reliability_pct=None,
    )


def schema_as_records() -> list[dict[str, str]]:
    """Format PERMIT_SCHEMA_FIELDS as display-ready dictionary rows for tables."""
    return [
        {
            "Field": str(item["field"]),
            "Type": str(item["type"]),
            "Required": str(item["required"]),
            "Description": str(item["description"]),
        }
        for item in PERMIT_SCHEMA_FIELDS
    ]


def evidence_as_records(items: list[EvidenceItem]) -> list[dict[str, str]]:
    """Format EvidenceItem objects as display-ready dictionary rows for tables."""
    return [
        {
            "Evidence ID": item.evidence_id,
            "Field": item.field,
            "Value": str(item.value),
            "Statement": item.extracted_statement,
            "Source Reference": item.source_reference,
        }
        for item in items
    ]


def get_step_position(page_key: str) -> tuple[int, int]:
    """Return (1-based step index, total steps) for a navigation page key."""
    total = len(NAV_SECTIONS)
    if page_key in NAV_SECTIONS:
        return (NAV_SECTIONS.index(page_key) + 1, total)
    return (1, total)


def format_nav_label(page_key: str) -> str:
    """Format a navigation key with its 1-based step prefix for sidebar display."""
    step_num, _ = get_step_position(page_key)
    return f"{step_num}. {page_key}"


DECIDED_STATUSES: frozenset[str] = frozenset(
    {"APPROVE", "NEEDS REVIEW", "INSUFFICIENT EVIDENCE"}
)


def completed_pipeline_steps(case_summary: CaseSummary) -> int:
    """Compute how many of the 9 auditing pipeline steps are complete for a case."""
    if case_summary.decision_status in DECIDED_STATUSES:
        steps = 8
    elif case_summary.evidence_count > 0:
        steps = 5
    elif case_summary.documents_count > 0:
        steps = 2
    else:
        steps = 0
    return max(0, min(steps, len(PIPELINE_STEPS)))
