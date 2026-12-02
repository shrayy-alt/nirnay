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
