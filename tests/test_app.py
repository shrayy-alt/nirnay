from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from src.models import NAV_SECTIONS

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


class TestNirnayApp(unittest.TestCase):
    def test_app_boots_with_title_and_default_session_state(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertIn("case_summary", at.session_state)
        self.assertEqual(
            at.session_state["case_summary"].scenario_name,
            "Community Workshop Permit",
        )
        titles = [el.value for el in at.title]
        self.assertTrue(any("Nirnay" in t for t in titles))

    def test_switching_all_eight_navigation_pages_renders_cleanly(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        for idx, section in enumerate(NAV_SECTIONS, start=1):
            at.sidebar.radio[0].set_value(section).run()
            self.assertFalse(
                at.exception,
                f"Exception when switching to {section}: {at.exception}",
            )
            if section == "Home Dashboard":
                self.assertTrue(any("Nirnay" in el.value for el in at.title))
            else:
                self.assertTrue(
                    any(section in el.value for el in at.header),
                    f"Expected header for {section}",
                )
            progress_texts = [el.proto.text for el in at.get("progress")]
            self.assertTrue(
                any(f"Step {idx} of 8" in txt for txt in progress_texts),
                f"Expected 'Step {idx} of 8' in progress text for {section}, got {progress_texts}",
            )

    def test_boundary_navigation_buttons_are_disabled_at_first_and_last_steps(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        prev_home = next(b for b in at.button if b.label == "← Previous Step")
        next_home = next(b for b in at.button if b.label == "Next Step →")
        self.assertTrue(prev_home.disabled)
        self.assertFalse(next_home.disabled)

        at.sidebar.radio[0].set_value(NAV_SECTIONS[-1]).run()
        prev_last = next(b for b in at.button if b.label == "← Previous Step")
        next_last = next(b for b in at.button if b.label == "Next Step →")
        self.assertFalse(prev_last.disabled)
        self.assertTrue(next_last.disabled)

    def test_document_upload_loads_sample_case_and_updates_summary(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("documents", at.session_state)
        self.assertEqual(at.session_state["documents"], [])

        at.sidebar.radio[0].set_value("Document Upload").run()
        load_btn = next(b for b in at.button if b.label == "Load Sample Case")
        load_btn.click().run()

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertGreater(len(at.session_state["documents"]), 0)
        self.assertEqual(
            at.session_state["case_summary"].documents_count,
            len(at.session_state["documents"]),
        )

    def test_evidence_analysis_extracts_sample_case_evidence(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("evidence_items", at.session_state)
        self.assertEqual(at.session_state["evidence_items"], [])

        at.sidebar.radio[0].set_value("Document Upload").run()
        next(b for b in at.button if b.label == "Load Sample Case").click().run()

        at.sidebar.radio[0].set_value("Evidence Analysis").run()
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertGreater(len(at.session_state["evidence_items"]), 0)
        self.assertEqual(
            at.session_state["case_summary"].evidence_count,
            len(at.session_state["evidence_items"]),
        )

    def test_conflict_detection_detects_and_resolves_conflict_end_to_end(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("analysis_result", at.session_state)
        self.assertIsNone(at.session_state["analysis_result"])

        at.sidebar.radio[0].set_value("Document Upload").run()
        at.selectbox[0].set_value("conflict_permit").run()
        next(b for b in at.button if b.label == "Load Sample Case").click().run()

        at.sidebar.radio[0].set_value("Evidence Analysis").run()
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        at.sidebar.radio[0].set_value("Conflict Detection").run()
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].conflicts_count, 1)
        self.assertIsNotNone(at.session_state["analysis_result"])

        at.text_input[0].set_value("Venue confirmation letter is authoritative.").run()
        next(b for b in at.button if b.label == "Resolve Conflict").click().run()

        self.assertFalse(at.exception, f"Unexpected exception on resolve: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].conflicts_count, 0)
        self.assertTrue(at.session_state["analysis_result"].conflicts[0].resolved)

    def test_decision_report_approves_clean_permit_end_to_end(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("decision_result", at.session_state)
        self.assertIsNone(at.session_state["decision_result"])

        at.sidebar.radio[0].set_value("Document Upload").run()
        at.selectbox[0].set_value("clean_permit").run()
        next(b for b in at.button if b.label == "Load Sample Case").click().run()

        at.sidebar.radio[0].set_value("Evidence Analysis").run()
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        at.sidebar.radio[0].set_value("Conflict Detection").run()
        at.sidebar.radio[0].set_value("Decision Report").run()

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].decision_status, "APPROVE")
        self.assertGreaterEqual(at.session_state["case_summary"].reliability_pct, 80)
        self.assertIsNotNone(at.session_state["decision_result"])

    def test_audit_snapshot_save_and_history_inspection_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = Path(tmpdir) / "app_test_audit.db"
            with patch("views.decision.DEFAULT_DB_PATH", temp_db), patch(
                "views.history.DEFAULT_DB_PATH", temp_db
            ):
                at = AppTest.from_file(APP_PATH, default_timeout=10).run()
                self.assertIn("last_audit_id", at.session_state)

                at.sidebar.radio[0].set_value("Document Upload").run()
                at.selectbox[0].set_value("clean_permit").run()
                next(b for b in at.button if b.label == "Load Sample Case").click().run()

                at.sidebar.radio[0].set_value("Evidence Analysis").run()
                next(b for b in at.button if b.label == "Extract Evidence").click().run()

                at.sidebar.radio[0].set_value("Conflict Detection").run()
                at.sidebar.radio[0].set_value("Decision Report").run()
                next(b for b in at.button if b.label == "Save Audit Snapshot").click().run()

                saved_id = at.session_state["last_audit_id"]
                self.assertIsNotNone(saved_id)
                self.assertTrue(str(saved_id).startswith("AUD-"))

                at.sidebar.radio[0].set_value("Audit History").run()
                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                self.assertTrue(
                    any(str(saved_id) in el.value for el in at.markdown)
                    or any(str(saved_id) in el.value for el in at.caption)
                    or len(at.selectbox) > 0
                )

    def test_audit_history_empty_db_renders_friendly_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = Path(tmpdir) / "empty_audit.db"
            with patch("views.history.DEFAULT_DB_PATH", temp_db):
                at = AppTest.from_file(APP_PATH, default_timeout=10).run()
                at.sidebar.radio[0].set_value("Audit History").run()
                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                infos = [el.value for el in at.info]
                self.assertTrue(any("No audit snapshots saved yet" in msg for msg in infos))

    def test_evidence_relationship_graph_renders_for_conflict_permit(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.sidebar.radio[0].set_value("Document Upload").run()
        at.selectbox[0].set_value("conflict_permit").run()
        next(b for b in at.button if b.label == "Load Sample Case").click().run()

        at.sidebar.radio[0].set_value("Evidence Analysis").run()
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        at.sidebar.radio[0].set_value("Conflict Detection").run()
        at.sidebar.radio[0].set_value("Decision Report").run()
        at.sidebar.radio[0].set_value("Evidence Relationship Graph").run()

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertGreater(len(at.get("plotly_chart")), 0)

    def test_outcome_feedback_records_and_tracks_accuracy_end_to_end(self) -> None:
        from src.database import compute_feedback_stats

        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = Path(tmpdir) / "feedback_test.db"
            with patch("views.decision.DEFAULT_DB_PATH", temp_db), patch(
                "views.feedback.DEFAULT_DB_PATH", temp_db
            ):
                at = AppTest.from_file(APP_PATH, default_timeout=10).run()
                at.sidebar.radio[0].set_value("Document Upload").run()
                at.selectbox[0].set_value("clean_permit").run()
                next(b for b in at.button if b.label == "Load Sample Case").click().run()

                at.sidebar.radio[0].set_value("Evidence Analysis").run()
                next(b for b in at.button if b.label == "Extract Evidence").click().run()

                at.sidebar.radio[0].set_value("Conflict Detection").run()
                at.sidebar.radio[0].set_value("Decision Report").run()
                next(b for b in at.button if b.label == "Save Audit Snapshot").click().run()

                at.sidebar.radio[0].set_value("Outcome Feedback").run()
                at.selectbox[1].set_value("NEEDS REVIEW").run()
                at.selectbox[2].set_value("Rule Gap").run()
                at.text_input[0].set_value("Actual venue inspection needed review.").run()
                next(b for b in at.button if b.label == "Record Outcome Feedback").click().run()

                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                stats = compute_feedback_stats(temp_db)
                self.assertEqual(stats["total"], 1)
                self.assertEqual(stats["mismatched"], 1)
                self.assertEqual(stats["failure_counts"]["Rule Gap"], 1)

    def test_guided_buttons_advance_and_return_between_steps(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        start_btn = next(b for b in at.button if b.label == "Start Audit →")
        start_btn.click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_section"], "Document Upload")

        next_btn = next(b for b in at.button if b.label == "Next Step →")
        next_btn.click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_section"], "Evidence Analysis")

        prev_btn = next(b for b in at.button if b.label == "← Previous Step")
        prev_btn.click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_section"], "Document Upload")

    def test_sidebar_shows_numbered_format_and_pipeline_caption(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        radio = at.sidebar.radio[0]
        self.assertEqual(radio.format_func("Home Dashboard"), "1. Home Dashboard")
        sidebar_captions = [c.value for c in at.sidebar.caption]
        self.assertTrue(
            any("Pipeline:" in text and "0 / 9" in text for text in sidebar_captions),
            f"Expected pipeline progress caption in sidebar, got: {sidebar_captions}",
        )


if __name__ == "__main__":
    unittest.main()
