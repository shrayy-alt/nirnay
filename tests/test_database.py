from pathlib import Path
import tempfile
import unittest

from src.database import (
    FAILURE_STAGES,
    VALID_OUTCOMES,
    compute_feedback_stats,
    get_audit_record,
    init_db,
    list_audit_records,
    list_feedback,
    save_audit_record,
    save_feedback,
)


def _sample_record(audit_id: str = "AUD-1001", timestamp: str = "2026-12-05T08:00:00+00:00") -> dict:
    return {
        "audit_id": audit_id,
        "timestamp": timestamp,
        "case_id": "CASE-001",
        "scenario_name": "Community Workshop Permit",
        "decision_generated": "APPROVE",
        "confidence_indicator": {"reliability_pct": 95},
    }


class TestDatabase(unittest.TestCase):
    def test_save_list_and_get_audit_record_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_audit.db"
            init_db(db_path)

            rec1 = _sample_record("AUD-1", "2026-12-05T08:00:00+00:00")
            rec2 = _sample_record("AUD-2", "2026-12-05T09:00:00+00:00")
            self.assertEqual(save_audit_record(rec1, db_path), "AUD-1")
            self.assertEqual(save_audit_record(rec2, db_path), "AUD-2")

            summaries = list_audit_records(db_path)
            self.assertEqual([row["audit_id"] for row in summaries], ["AUD-2", "AUD-1"])

            loaded = get_audit_record("AUD-1", db_path)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["decision_generated"], "APPROVE")
            self.assertIsNone(get_audit_record("AUD-MISSING", db_path))

    def test_duplicate_audit_id_is_rejected_for_immutability(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_audit.db"
            init_db(db_path)
            rec = _sample_record("AUD-IMMUTABLE")
            save_audit_record(rec, db_path)
            with self.assertRaises(ValueError):
                save_audit_record(rec, db_path)

    def test_outcome_feedback_validation_and_reliability_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_feedback.db"
            init_db(db_path)

            empty_stats = compute_feedback_stats(db_path)
            self.assertEqual(empty_stats["total"], 0)
            self.assertIsNone(empty_stats["accuracy_pct"])

            save_audit_record(_sample_record("AUD-1"), db_path)
            save_audit_record(_sample_record("AUD-2"), db_path)

            with self.assertRaises(ValueError):
                save_feedback("AUD-MISSING", "APPROVE", "None (Matched)", "", db_path)
            with self.assertRaises(ValueError):
                save_feedback("AUD-1", "UNKNOWN", "None (Matched)", "", db_path)
            with self.assertRaises(ValueError):
                save_feedback("AUD-1", "NEEDS REVIEW", "None (Matched)", "", db_path)

            fb1 = save_feedback("AUD-1", "APPROVE", "None (Matched)", "Correctly approved", db_path)
            fb2 = save_feedback("AUD-2", "NEEDS REVIEW", "Rule Gap", "Capacity missed", db_path)
            self.assertTrue(fb1.startswith("FB-"))
            self.assertTrue(fb2.startswith("FB-"))

            rows = list_feedback(db_path)
            self.assertEqual(len(rows), 2)

            stats = compute_feedback_stats(db_path)
            self.assertEqual(stats["total"], 2)
            self.assertEqual(stats["matched"], 1)
            self.assertEqual(stats["mismatched"], 1)
            self.assertEqual(stats["accuracy_pct"], 50.0)
            self.assertEqual(stats["failure_counts"]["Rule Gap"], 1)
            self.assertIn("APPROVE", VALID_OUTCOMES)
            self.assertIn("Rule Gap", FAILURE_STAGES)


if __name__ == "__main__":
    unittest.main()
