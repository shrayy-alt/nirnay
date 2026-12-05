from pathlib import Path
import unittest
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
        for section in NAV_SECTIONS:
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
