import json
import unittest

from src.ai_extractor import extract_evidence_from_documents
from src.analyzer import analyze_evidence, compute_effective_values, resolve_conflict
from src.audit import audit_record_to_json, build_audit_record
from src.decision_engine import evaluate_permit_decision
from src.extractor import load_sample_case
from src.models import init_case_summary


class TestAudit(unittest.TestCase):
    def test_build_audit_record_includes_all_required_fields_and_resolutions(self) -> None:
        docs = load_sample_case("conflict_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)
        resolved = resolve_conflict(
            analysis.conflicts[0],
            analysis.conflicts[0].items[1].evidence_id,
            "Venue confirmation letter overrides application date.",
        )
        analysis.conflicts[0] = resolved
        analysis.effective_values = compute_effective_values(items, analysis.conflicts)

        summary = init_case_summary()
        summary.documents_count = len(docs)
        summary.evidence_count = len(items)
        summary.conflicts_count = 0
        decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        summary.decision_status = decision.outcome
        summary.reliability_pct = decision.reliability_pct

        record = build_audit_record(summary, docs, items, analysis, decision)

        required_keys = {
            "audit_id",
            "timestamp",
            "case_id",
            "scenario_name",
            "source_provenance",
            "evidence_considered",
            "conflicting_evidence",
            "human_resolutions",
            "missing_information",
            "rules_applied",
            "decision_generated",
            "explanation",
            "confidence_indicator",
        }
        self.assertTrue(required_keys.issubset(record.keys()))
        self.assertTrue(record["audit_id"].startswith("AUD-"))
        self.assertEqual(record["decision_generated"], "NEEDS REVIEW")
        self.assertEqual(len(record["conflicting_evidence"]), 1)
        self.assertEqual(len(record["human_resolutions"]), 1)
        self.assertEqual(
            record["human_resolutions"][0]["resolution_note"],
            "Venue confirmation letter overrides application date.",
        )

        serialized = audit_record_to_json(record)
        roundtrip = json.loads(serialized)
        self.assertEqual(roundtrip["audit_id"], record["audit_id"])


if __name__ == "__main__":
    unittest.main()
