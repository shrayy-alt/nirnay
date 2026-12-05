import unittest
from unittest.mock import patch
from src.models import (
    AnalysisResult,
    Conflict,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
    NAV_SECTIONS,
    PageText,
    RuleCheck,
    init_case_summary,
)
from views import VIEW_REGISTRY, render_page
from views.common import navigate_to
from views.conflicts import apply_analysis_result
from views.decision import apply_decision_result
from views.evidence import apply_extracted_evidence
from views.upload import apply_loaded_documents


class TestViewsRegistry(unittest.TestCase):
    def test_view_registry_covers_all_nav_sections_in_order(self) -> None:
        self.assertEqual(tuple(VIEW_REGISTRY.keys()), NAV_SECTIONS)
        for key, fn in VIEW_REGISTRY.items():
            self.assertTrue(callable(fn), f"View for {key} must be callable")

    def test_unknown_page_key_falls_back_to_home_dashboard(self) -> None:
        summary = init_case_summary()
        with patch("views.st.warning") as mock_warn, patch(
            "views.render_step_progress"
        ) as mock_progress, patch(
            "views.render_step_navigation"
        ) as mock_nav, patch.dict(
            VIEW_REGISTRY, {"Home Dashboard": lambda s: None}
        ):
            rendered_key = render_page("Nonexistent Page", summary)
        self.assertEqual(rendered_key, "Home Dashboard")
        mock_warn.assert_called_once()
        mock_progress.assert_called_once_with("Home Dashboard")
        mock_nav.assert_called_once_with("Home Dashboard")

    def test_navigate_to_updates_session_state_only_for_valid_sections(self) -> None:
        fake_state: dict[str, str] = {"nav_section": "Home Dashboard"}
        with patch("views.common.st.session_state", fake_state):
            navigate_to("Document Upload")
            self.assertEqual(fake_state["nav_section"], "Document Upload")
            navigate_to("Not A Real Page")
            self.assertEqual(fake_state["nav_section"], "Document Upload")

    def test_stage_views_use_friendly_coming_next_copy(self) -> None:
        summary = init_case_summary()
        stage_modules = (
            "graph",
            "history",
            "feedback",
        )
        for mod_name in stage_modules:
            with patch(f"views.{mod_name}.render_planned_stage") as mock_stage:
                VIEW_REGISTRY[
                    {
                        "graph": "Evidence Relationship Graph",
                        "history": "Audit History",
                        "feedback": "Outcome Feedback",
                    }[mod_name]
                ](summary)
            mock_stage.assert_called_once()
            milestone_label = mock_stage.call_args.kwargs.get("milestone_label", "")
            self.assertIn("Coming Next", milestone_label)
            self.assertNotIn("Milestone", milestone_label)
            self.assertNotIn("Stage ", milestone_label)

    def test_apply_loaded_documents_updates_count_and_resets_stale_state(self) -> None:
        summary = init_case_summary()
        summary.evidence_count = 4
        summary.conflicts_count = 2
        summary.decision_status = "APPROVE"
        summary.reliability_pct = 90
        docs = [
            ExtractedDocument(
                doc_id="DOC-1",
                filename="app.txt",
                file_type="txt",
                pages=[PageText(1, "hello")],
                total_chars=5,
            )
        ]
        fake_state: dict[str, object] = {
            "evidence_items": ["stale"],
            "extraction_mode": "claude",
        }
        with patch("views.upload.st.session_state", fake_state):
            apply_loaded_documents(docs, summary)
        self.assertEqual(fake_state["documents"], docs)
        self.assertEqual(fake_state["evidence_items"], [])
        self.assertEqual(fake_state["extraction_mode"], "")
        self.assertEqual(summary.documents_count, 1)
        self.assertEqual(summary.evidence_count, 0)
        self.assertEqual(summary.conflicts_count, 0)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_apply_decision_result_updates_case_summary_and_session(self) -> None:
        summary = init_case_summary()
        decision = DecisionResult(
            outcome="APPROVE",
            explanation="Passed all rules.",
            rule_checks=[RuleCheck("RULE-1", "Required Fields", True, "OK")],
            reliability_pct=96,
            reliability_label="Heuristic indicator",
            uncertainty_notes=[],
            supporting_evidence_ids=["EV-1"],
        )
        fake_state: dict[str, object] = {}
        with patch("views.decision.st.session_state", fake_state):
            apply_decision_result(decision, summary)
        self.assertEqual(fake_state["decision_result"], decision)
        self.assertEqual(summary.decision_status, "APPROVE")
        self.assertEqual(summary.reliability_pct, 96)

    def test_apply_analysis_result_counts_only_unresolved_conflicts(self) -> None:
        summary = init_case_summary()
        summary.decision_status = "APPROVE"
        item1 = EvidenceItem("EV-1", "a.txt", 1, "Date: 2026-05-10", "event_date", "2026-05-10", "a.txt — Page 1")
        item2 = EvidenceItem("EV-2", "b.txt", 1, "Date: 2026-05-12", "event_date", "2026-05-12", "b.txt — Page 1")
        c_unresolved = Conflict("CONF-1", "event_date", [item1, item2], resolved=False)
        c_resolved = Conflict("CONF-2", "venue_name", [item1, item2], resolved=True, chosen_evidence_id="EV-1", resolution_note="ok")
        result = AnalysisResult(conflicts=[c_unresolved, c_resolved], missing_fields=[], effective_values={})
        fake_state: dict[str, object] = {}
        with patch("views.conflicts.st.session_state", fake_state):
            apply_analysis_result(result, summary)
        self.assertEqual(fake_state["analysis_result"], result)
        self.assertEqual(summary.conflicts_count, 1)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_apply_decision_result_updates_case_summary_and_session(self) -> None:
        summary = init_case_summary()
        decision = DecisionResult(
            outcome="APPROVE",
            explanation="Passed all rules.",
            rule_checks=[RuleCheck("RULE-1", "Required Fields", True, "OK")],
            reliability_pct=96,
            reliability_label="Heuristic indicator",
            uncertainty_notes=[],
            supporting_evidence_ids=["EV-1"],
        )
        fake_state: dict[str, object] = {}
        with patch("views.decision.st.session_state", fake_state):
            apply_decision_result(decision, summary)
        self.assertEqual(fake_state["decision_result"], decision)
        self.assertEqual(summary.decision_status, "APPROVE")
        self.assertEqual(summary.reliability_pct, 96)

    def test_apply_extracted_evidence_updates_state_and_resets_downstream(self) -> None:
        summary = init_case_summary()
        summary.conflicts_count = 1
        summary.decision_status = "NEEDS REVIEW"
        summary.reliability_pct = 70
        items = [
            EvidenceItem(
                evidence_id="EV-1",
                source_document="application_form.txt",
                page_number=1,
                extracted_statement="Expected Attendees: 35",
                field="expected_attendees",
                value=35,
                source_reference="application_form.txt — Page 1",
            )
        ]
        fake_state: dict[str, object] = {}
        with patch("views.evidence.st.session_state", fake_state):
            apply_extracted_evidence(items, "sample_fallback", summary)
        self.assertEqual(fake_state["evidence_items"], items)
        self.assertEqual(fake_state["extraction_mode"], "sample_fallback")
        self.assertEqual(summary.evidence_count, 1)
        self.assertEqual(summary.conflicts_count, 0)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_apply_decision_result_updates_case_summary_and_session(self) -> None:
        summary = init_case_summary()
        decision = DecisionResult(
            outcome="APPROVE",
            explanation="Passed all rules.",
            rule_checks=[RuleCheck("RULE-1", "Required Fields", True, "OK")],
            reliability_pct=96,
            reliability_label="Heuristic indicator",
            uncertainty_notes=[],
            supporting_evidence_ids=["EV-1"],
        )
        fake_state: dict[str, object] = {}
        with patch("views.decision.st.session_state", fake_state):
            apply_decision_result(decision, summary)
        self.assertEqual(fake_state["decision_result"], decision)
        self.assertEqual(summary.decision_status, "APPROVE")
        self.assertEqual(summary.reliability_pct, 96)

    def test_apply_analysis_result_counts_only_unresolved_conflicts(self) -> None:
        summary = init_case_summary()
        summary.decision_status = "APPROVE"
        item1 = EvidenceItem("EV-1", "a.txt", 1, "Date: 2026-05-10", "event_date", "2026-05-10", "a.txt — Page 1")
        item2 = EvidenceItem("EV-2", "b.txt", 1, "Date: 2026-05-12", "event_date", "2026-05-12", "b.txt — Page 1")
        c_unresolved = Conflict("CONF-1", "event_date", [item1, item2], resolved=False)
        c_resolved = Conflict("CONF-2", "venue_name", [item1, item2], resolved=True, chosen_evidence_id="EV-1", resolution_note="ok")
        result = AnalysisResult(conflicts=[c_unresolved, c_resolved], missing_fields=[], effective_values={})
        fake_state: dict[str, object] = {}
        with patch("views.conflicts.st.session_state", fake_state):
            apply_analysis_result(result, summary)
        self.assertEqual(fake_state["analysis_result"], result)
        self.assertEqual(summary.conflicts_count, 1)
        self.assertEqual(summary.decision_status, "Pending")
        self.assertIsNone(summary.reliability_pct)

    def test_apply_decision_result_updates_case_summary_and_session(self) -> None:
        summary = init_case_summary()
        decision = DecisionResult(
            outcome="APPROVE",
            explanation="Passed all rules.",
            rule_checks=[RuleCheck("RULE-1", "Required Fields", True, "OK")],
            reliability_pct=96,
            reliability_label="Heuristic indicator",
            uncertainty_notes=[],
            supporting_evidence_ids=["EV-1"],
        )
        fake_state: dict[str, object] = {}
        with patch("views.decision.st.session_state", fake_state):
            apply_decision_result(decision, summary)
        self.assertEqual(fake_state["decision_result"], decision)
        self.assertEqual(summary.decision_status, "APPROVE")
        self.assertEqual(summary.reliability_pct, 96)

    def test_unknown_page_key_unmocked_renders_home_dashboard_fallback(self) -> None:
        import logging

        summary = init_case_summary()
        st_logger = logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context")
        prev_level = st_logger.level
        st_logger.setLevel(logging.ERROR)
        try:
            with patch("views.st.warning") as mock_warn:
                rendered_key = render_page("Nonexistent Page", summary)
        finally:
            st_logger.setLevel(prev_level)
        self.assertEqual(rendered_key, "Home Dashboard")
        mock_warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
