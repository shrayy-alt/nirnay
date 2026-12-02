import unittest
from pathlib import Path
from src.models import (
    CaseSummary,
    NAV_SECTIONS,
    PERMIT_SCHEMA_FIELDS,
    init_case_summary,
    schema_as_records,
)


class TestModels(unittest.TestCase):
    def test_nav_sections_match_eight_required_screens(self) -> None:
        self.assertEqual(
            NAV_SECTIONS,
            (
                "Home Dashboard",
                "Document Upload",
                "Evidence Analysis",
                "Conflict Detection",
                "Decision Report",
                "Evidence Relationship Graph",
                "Audit History",
                "Outcome Feedback",
            ),
        )

    def test_permit_schema_contains_all_spec_fields(self) -> None:
        field_names = [item["field"] for item in PERMIT_SCHEMA_FIELDS]
        self.assertEqual(
            field_names,
            [
                "applicant_name",
                "workshop_title",
                "event_date",
                "venue_name",
                "expected_attendees",
                "venue_capacity",
                "safety_checklist_signed",
                "amplified_audio",
                "quiet_hours_compliant",
                "liability_waiver_acknowledged",
            ],
        )

    def test_init_case_summary_defaults(self) -> None:
        summary = init_case_summary()
        self.assertIsInstance(summary, CaseSummary)
        self.assertEqual(summary.scenario_name, "Community Workshop Permit")
        self.assertEqual(summary.documents_count, 0)
        self.assertEqual(summary.evidence_count, 0)
        self.assertEqual(summary.conflicts_count, 0)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_schema_as_records_formats_rows_for_display(self) -> None:
        rows = schema_as_records()
        self.assertEqual(len(rows), 10)
        self.assertEqual(set(rows[0].keys()), {"Field", "Type", "Required", "Description"})

    def test_gitignore_excludes_secrets_and_local_databases(self) -> None:
        gitignore_text = Path(".gitignore").read_text(encoding="utf-8")
        for pattern in [".env", "*.db", "__pycache__/", ".venv/"]:
            self.assertIn(pattern, gitignore_text)


if __name__ == "__main__":
    unittest.main()
