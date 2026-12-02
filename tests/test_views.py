import unittest
from unittest.mock import patch
from src.models import NAV_SECTIONS, init_case_summary
from views import VIEW_REGISTRY, render_page


class TestViewsRegistry(unittest.TestCase):
    def test_view_registry_covers_all_nav_sections_in_order(self) -> None:
        self.assertEqual(tuple(VIEW_REGISTRY.keys()), NAV_SECTIONS)
        for key, fn in VIEW_REGISTRY.items():
            self.assertTrue(callable(fn), f"View for {key} must be callable")

    def test_unknown_page_key_falls_back_to_home_dashboard(self) -> None:
        summary = init_case_summary()
        with patch("views.st.warning") as mock_warn, patch.dict(
            VIEW_REGISTRY, {"Home Dashboard": lambda s: None}
        ):
            rendered_key = render_page("Nonexistent Page", summary)
        self.assertEqual(rendered_key, "Home Dashboard")
        mock_warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
