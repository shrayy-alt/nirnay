import unittest
from unittest.mock import patch
from src.models import NAV_SECTIONS, init_case_summary
from views import VIEW_REGISTRY, render_page
from views.common import navigate_to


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
            "upload",
            "evidence",
            "conflicts",
            "decision",
            "graph",
            "history",
            "feedback",
        )
        for mod_name in stage_modules:
            with patch(f"views.{mod_name}.render_planned_stage") as mock_stage:
                VIEW_REGISTRY[
                    {
                        "upload": "Document Upload",
                        "evidence": "Evidence Analysis",
                        "conflicts": "Conflict Detection",
                        "decision": "Decision Report",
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
