from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from src.models import NAV_SECTIONS

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _go(at: AppTest, section: str) -> None:
    """Click a sidebar navigation button in AppTest."""
    at.sidebar.button(key=f"nav_btn_{section}").click().run()


class TestNirnayApp(unittest.TestCase):
    def setUp(self) -> None:
        """Keep AppTest runs deterministic and offline even when .env has a live API key."""
        self._key_patcher = patch("src.ai_extractor.has_configured_api_key", return_value=False)
        self._key_patcher.start()
        self.addCleanup(self._key_patcher.stop)

    def test_app_boots_with_title_and_default_session_state(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertIn("case_summary", at.session_state)
        self.assertEqual(
            at.session_state["case_summary"].scenario_name,
            "Community Workshop Permit",
        )
        markdown_texts = [el.value for el in at.markdown]
        self.assertTrue(any("Welcome to" in t and "Nirnay" in t for t in markdown_texts))
        self.assertTrue(any("Transparent AI. Trustworthy Decisions." in t for t in markdown_texts))

    def test_switching_all_eight_navigation_pages_renders_cleanly(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        for idx, section in enumerate(NAV_SECTIONS, start=1):
            _go(at, section)
            self.assertFalse(
                at.exception,
                f"Exception when switching to {section}: {at.exception}",
            )
            markdown_texts = [el.value for el in at.markdown]
            if section == "Home Dashboard":
                self.assertTrue(any("Welcome to" in el.value for el in at.markdown))
            else:
                self.assertTrue(
                    any(section in el.value for el in at.header),
                    f"Expected header for {section}",
                )
                self.assertTrue(
                    any(f"{idx} of 8" in txt for txt in markdown_texts),
                    f"Expected '{idx} of 8' counter for {section}",
                )

    def test_theme_toggle_switches_between_light_and_dark(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertEqual(at.session_state["theme_mode"], "light")
        at.button(key="top_theme_toggle").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["theme_mode"], "dark")
        at.button(key="top_theme_toggle").click().run()
        self.assertEqual(at.session_state["theme_mode"], "light")

    def test_quick_action_cards_and_back_button_navigate_cleanly(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.button(key="qa_upload").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_section"], "Document Upload")

        back_btn = next(b for b in at.button if b.label == "←")
        back_btn.click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_section"], "Home Dashboard")

    def test_sidebar_shows_workspace_monitoring_and_case_overview_card(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        sidebar_markdown = [m.value for m in at.sidebar.markdown]
        self.assertTrue(any("WORKSPACE" in m for m in sidebar_markdown))
        self.assertTrue(any("MONITORING" in m for m in sidebar_markdown))
        self.assertTrue(
            any("Case Overview" in m and "0 / 9 stages" in m for m in sidebar_markdown),
            f"Expected Case Overview card in sidebar, got: {sidebar_markdown}",
        )

    def test_document_upload_loads_sample_case_and_updates_summary(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("documents", at.session_state)
        self.assertEqual(at.session_state["documents"], [])

        _go(at, "Document Upload")
        at.button(key="sample_btn_conflict_permit").click().run()

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertGreater(len(at.session_state["documents"]), 0)
        self.assertEqual(
            at.session_state["case_summary"].documents_count,
            len(at.session_state["documents"]),
        )

    def test_evidence_analysis_extracts_sample_case_evidence(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        self.assertIn("evidence_items", at.session_state)

        _go(at, "Document Upload")
        at.button(key="sample_btn_conflict_permit").click().run()

        _go(at, "Evidence Analysis")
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

        _go(at, "Document Upload")
        at.button(key="sample_btn_conflict_permit").click().run()

        _go(at, "Evidence Analysis")
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        _go(at, "Conflict Detection")
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].conflicts_count, 1)

        at.text_input[0].set_value("Venue confirmation letter is authoritative.").run()
        next(b for b in at.button if b.label == "Resolve Conflict").click().run()

        self.assertFalse(at.exception, f"Unexpected exception on resolve: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].conflicts_count, 0)
        self.assertTrue(at.session_state["analysis_result"].conflicts[0].resolved)

    def test_decision_report_approves_clean_permit_end_to_end(self) -> None:
        from src.extractor import load_sample_case

        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        clean_docs = load_sample_case("clean_permit")
        at.session_state["documents"] = clean_docs
        at.session_state["case_summary"].documents_count = len(clean_docs)

        _go(at, "Evidence Analysis")
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        _go(at, "Conflict Detection")
        _go(at, "Decision Report")

        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertEqual(at.session_state["case_summary"].decision_status, "APPROVE")
        self.assertGreaterEqual(at.session_state["case_summary"].reliability_pct, 80)
        self.assertTrue(
            any("Evidence Reliability Meter" in el.value for el in at.markdown)
        )

    def test_audit_snapshot_save_and_history_inspection_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = Path(tmpdir) / "app_test_audit.db"
            with patch("views.decision.DEFAULT_DB_PATH", temp_db), patch(
                "views.history.DEFAULT_DB_PATH", temp_db
            ):
                at = AppTest.from_file(APP_PATH, default_timeout=10).run()
                _go(at, "Document Upload")
                at.button(key="sample_btn_conflict_permit").click().run()

                _go(at, "Evidence Analysis")
                next(b for b in at.button if b.label == "Extract Evidence").click().run()

                _go(at, "Conflict Detection")
                _go(at, "Decision Report")
                next(b for b in at.button if b.label == "Save Audit Snapshot").click().run()

                saved_id = at.session_state["last_audit_id"]
                self.assertIsNotNone(saved_id)
                self.assertTrue(str(saved_id).startswith("AUD-"))

                _go(at, "Audit History")
                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                self.assertTrue(len(at.selectbox) > 0)

    def test_audit_history_empty_db_renders_friendly_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = Path(tmpdir) / "empty_audit.db"
            with patch("views.history.DEFAULT_DB_PATH", temp_db):
                at = AppTest.from_file(APP_PATH, default_timeout=10).run()
                _go(at, "Audit History")
                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                infos = [el.value for el in at.info]
                self.assertTrue(any("No audit snapshots saved yet" in msg for msg in infos))

    def test_evidence_relationship_graph_renders_for_conflict_permit(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        _go(at, "Document Upload")
        at.button(key="sample_btn_conflict_permit").click().run()

        _go(at, "Evidence Analysis")
        next(b for b in at.button if b.label == "Extract Evidence").click().run()

        _go(at, "Conflict Detection")
        _go(at, "Decision Report")
        _go(at, "Evidence Relationship Graph")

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
                _go(at, "Document Upload")
                at.button(key="sample_btn_conflict_permit").click().run()

                _go(at, "Evidence Analysis")
                next(b for b in at.button if b.label == "Extract Evidence").click().run()

                _go(at, "Conflict Detection")
                _go(at, "Decision Report")
                next(b for b in at.button if b.label == "Save Audit Snapshot").click().run()

                _go(at, "Outcome Feedback")
                at.selectbox[1].set_value("APPROVE").run()
                at.selectbox[2].set_value("Rule Gap").run()
                at.text_input[0].set_value("Actual venue inspection needed review.").run()
                next(b for b in at.button if b.label == "Record Outcome Feedback").click().run()

                self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
                stats = compute_feedback_stats(temp_db)
                self.assertEqual(stats["total"], 1)
                self.assertEqual(stats["mismatched"], 1)
                self.assertEqual(stats["failure_counts"]["Rule Gap"], 1)


if __name__ == "__main__":
    unittest.main()
