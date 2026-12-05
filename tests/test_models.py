import unittest
from pathlib import Path
from src.models import (
    AnalysisResult,
    CaseSummary,
    Conflict,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
    NAV_SECTIONS,
    PERMIT_SCHEMA_FIELDS,
    PIPELINE_STEPS,
    PageText,
    RuleCheck,
    completed_pipeline_steps,
    evidence_as_records,
    format_nav_label,
    get_step_position,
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

    def test_pipeline_steps_contains_nine_ordered_stages(self) -> None:
        self.assertEqual(len(PIPELINE_STEPS), 9)
        self.assertEqual(PIPELINE_STEPS[0], "Document Upload")
        self.assertEqual(PIPELINE_STEPS[-1], "Outcome Feedback")

    def test_get_step_position_returns_one_based_index_and_fallback(self) -> None:
        self.assertEqual(get_step_position("Home Dashboard"), (1, 8))
        self.assertEqual(get_step_position("Document Upload"), (2, 8))
        self.assertEqual(get_step_position("Outcome Feedback"), (8, 8))
        self.assertEqual(get_step_position("Unknown Page"), (1, 8))

    def test_format_nav_label_prefixes_step_number(self) -> None:
        self.assertEqual(format_nav_label("Home Dashboard"), "1. Home Dashboard")
        self.assertEqual(format_nav_label("Outcome Feedback"), "8. Outcome Feedback")
        self.assertEqual(format_nav_label("Unknown Page"), "1. Unknown Page")

    def test_completed_pipeline_steps_bounds_across_case_states(self) -> None:
        empty = init_case_summary()
        self.assertEqual(completed_pipeline_steps(empty), 0)

        with_docs = CaseSummary("C1", "Community Workshop Permit", 2, 0, 0, "Pending", None)
        self.assertEqual(completed_pipeline_steps(with_docs), 2)

        with_evidence = CaseSummary("C1", "Community Workshop Permit", 2, 5, 1, "Pending", None)
        self.assertEqual(completed_pipeline_steps(with_evidence), 5)

        decided = CaseSummary("C1", "Community Workshop Permit", 2, 5, 0, "APPROVE", 90)
        self.assertEqual(completed_pipeline_steps(decided), 8)

        negative_docs = CaseSummary("C1", "Community Workshop Permit", -1, 0, 0, "Pending", None)
        self.assertEqual(completed_pipeline_steps(negative_docs), 0)

        in_progress = CaseSummary("C1", "Community Workshop Permit", 0, 0, 0, "In Progress", None)
        self.assertEqual(completed_pipeline_steps(in_progress), 0)

        blank_status = CaseSummary("C1", "Community Workshop Permit", 0, 0, 0, "", None)
        self.assertEqual(completed_pipeline_steps(blank_status), 0)

    def test_page_text_and_extracted_document_store_provenance(self) -> None:
        page = PageText(page_number=1, text="Applicant: Priya Nair")
        doc = ExtractedDocument(
            doc_id="DOC-1",
            filename="application.pdf",
            file_type="pdf",
            pages=[page],
            total_chars=len(page.text),
        )
        self.assertEqual(doc.doc_id, "DOC-1")
        self.assertEqual(doc.filename, "application.pdf")
        self.assertEqual(doc.file_type, "pdf")
        self.assertEqual(doc.pages[0].page_number, 1)
        self.assertEqual(doc.total_chars, 21)

    def test_evidence_item_and_records_formatting(self) -> None:
        item = EvidenceItem(
            evidence_id="EV-1",
            source_document="application_form.txt",
            page_number=1,
            extracted_statement="Expected Attendees: 35",
            field="expected_attendees",
            value=35,
            source_reference="application_form.txt — Page 1",
        )
        rows = evidence_as_records([item])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Evidence ID"], "EV-1")
        self.assertEqual(rows[0]["Field"], "expected_attendees")
        self.assertEqual(rows[0]["Value"], "35")
        self.assertEqual(rows[0]["Source Reference"], "application_form.txt — Page 1")

    def test_conflict_and_analysis_result_defaults(self) -> None:
        item1 = EvidenceItem("EV-1", "a.txt", 1, "Date: 2026-05-10", "event_date", "2026-05-10", "a.txt — Page 1")
        item2 = EvidenceItem("EV-2", "b.txt", 1, "Date: 2026-05-12", "event_date", "2026-05-12", "b.txt — Page 1")
        conflict = Conflict(conflict_id="CONF-1", field="event_date", items=[item1, item2])
        self.assertFalse(conflict.resolved)
        self.assertIsNone(conflict.chosen_evidence_id)
        self.assertEqual(conflict.resolution_note, "")
        analysis = AnalysisResult(
            conflicts=[conflict],
            missing_fields=["venue_capacity"],
            effective_values={"applicant_name": "Rohan"},
        )
        self.assertEqual(len(analysis.conflicts), 1)
        self.assertEqual(analysis.missing_fields, ["venue_capacity"])

    def test_rule_check_and_decision_result_store_trace(self) -> None:
        check = RuleCheck("RULE-1", "Required Fields", True, "All fields present")
        decision = DecisionResult(
            outcome="APPROVE",
            explanation="All permit checks passed.",
            rule_checks=[check],
            reliability_pct=95,
            reliability_label="Heuristic indicator",
            uncertainty_notes=[],
            supporting_evidence_ids=["EV-1"],
        )
        self.assertEqual(decision.outcome, "APPROVE")
        self.assertEqual(decision.rule_checks[0].rule_id, "RULE-1")
        self.assertEqual(decision.reliability_pct, 95)


if __name__ == "__main__":
    unittest.main()
