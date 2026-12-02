from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest
from src.models import NAV_SECTIONS

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


class TestNirnayApp(unittest.TestCase):
    def test_app_boots_with_title_and_default_session_state(self) -> None:
        at = AppTest.from_file(APP_PATH).run()
        self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")
        self.assertIn("case_summary", at.session_state)
        self.assertEqual(
            at.session_state["case_summary"].scenario_name,
            "Community Workshop Permit",
        )
        titles = [el.value for el in at.title]
        self.assertTrue(any("Nirnay" in t for t in titles))

    def test_switching_all_eight_navigation_pages_renders_cleanly(self) -> None:
        at = AppTest.from_file(APP_PATH).run()
        for section in NAV_SECTIONS:
            at.sidebar.radio[0].set_value(section).run()
            self.assertFalse(
                at.exception,
                f"Exception when switching to {section}: {at.exception}",
            )


if __name__ == "__main__":
    unittest.main()
