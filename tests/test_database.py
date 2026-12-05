from pathlib import Path
import tempfile
import unittest

from src.database import (
    get_audit_record,
    init_db,
    list_audit_records,
    save_audit_record,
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


if __name__ == "__main__":
    unittest.main()
