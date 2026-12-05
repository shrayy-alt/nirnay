import unittest

from src.ai_extractor import extract_evidence_from_documents
from src.analyzer import analyze_evidence, compute_effective_values, resolve_conflict
from src.decision_engine import (
    RELIABILITY_DISCLAIMER,
    compute_reliability_indicator,
    evaluate_permit_decision,
)
from src.extractor import load_sample_case
from src.models import AnalysisResult, EvidenceItem


class TestDecisionEngine(unittest.TestCase):
    def test_clean_permit_evaluates_to_approve(self) -> None:
        docs = load_sample_case("clean_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)
        decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        self.assertEqual(decision.outcome, "APPROVE")
        self.assertTrue(all(check.passed for check in decision.rule_checks))
        self.assertGreaterEqual(decision.reliability_pct, 80)
        self.assertLessEqual(decision.reliability_pct, 100)
        self.assertIn("not a statistical probability", decision.reliability_label.lower())

    def test_conflict_permit_unresolved_and_resolved_both_need_review(self) -> None:
        docs = load_sample_case("conflict_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)

        unresolved_decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        self.assertEqual(unresolved_decision.outcome, "NEEDS REVIEW")
        rule_map = {r.rule_id: r for r in unresolved_decision.rule_checks}
        self.assertFalse(rule_map["RULE-2"].passed)
        self.assertFalse(rule_map["RULE-3"].passed)

        resolved_conflict = resolve_conflict(
            analysis.conflicts[0],
            analysis.conflicts[0].items[1].evidence_id,
            "Venue confirmation overrides application date.",
        )
        analysis.conflicts[0] = resolved_conflict
        analysis.effective_values = compute_effective_values(items, analysis.conflicts)

        resolved_decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        self.assertEqual(resolved_decision.outcome, "NEEDS REVIEW")
        rule_map_after = {r.rule_id: r for r in resolved_decision.rule_checks}
        self.assertTrue(rule_map_after["RULE-2"].passed)
        self.assertFalse(rule_map_after["RULE-3"].passed)

    def test_incomplete_permit_evaluates_to_insufficient_evidence(self) -> None:
        docs = load_sample_case("incomplete_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)
        decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        self.assertEqual(decision.outcome, "INSUFFICIENT EVIDENCE")
        self.assertFalse(decision.rule_checks[0].passed)
        self.assertLess(decision.reliability_pct, 80)
        self.assertGreater(len(decision.uncertainty_notes), 0)

    def test_amplified_audio_without_quiet_hours_compliance_needs_review(self) -> None:
        items = [
            EvidenceItem("EV-1", "a.txt", 1, "Name: A", "applicant_name", "A", "a.txt — Page 1"),
            EvidenceItem("EV-2", "a.txt", 1, "Title: B", "workshop_title", "B", "a.txt — Page 1"),
            EvidenceItem("EV-3", "a.txt", 1, "Date: 2026-07-01", "event_date", "2026-07-01", "a.txt — Page 1"),
            EvidenceItem("EV-4", "a.txt", 1, "Venue: Hall", "venue_name", "Hall", "a.txt — Page 1"),
            EvidenceItem("EV-5", "a.txt", 1, "Attendees: 20", "expected_attendees", 20, "a.txt — Page 1"),
            EvidenceItem("EV-6", "a.txt", 1, "Capacity: 30", "venue_capacity", 30, "a.txt — Page 1"),
            EvidenceItem("EV-7", "a.txt", 1, "Safety: Yes", "safety_checklist_signed", True, "a.txt — Page 1"),
            EvidenceItem("EV-8", "a.txt", 1, "Waiver: Yes", "liability_waiver_acknowledged", True, "a.txt — Page 1"),
            EvidenceItem("EV-9", "a.txt", 1, "Audio: Yes", "amplified_audio", True, "a.txt — Page 1"),
            EvidenceItem("EV-10", "a.txt", 1, "Quiet: No", "quiet_hours_compliant", False, "a.txt — Page 1"),
        ]
        analysis = analyze_evidence(items)
        decision = evaluate_permit_decision(analysis, items, docs_count=1)
        self.assertEqual(decision.outcome, "NEEDS REVIEW")
        rule_map = {r.rule_id: r for r in decision.rule_checks}
        self.assertFalse(rule_map["RULE-6"].passed)

    def test_reliability_indicator_bounds_and_disclaimer(self) -> None:
        analysis = AnalysisResult(
            conflicts=[],
            missing_fields=["expected_attendees", "venue_capacity", "safety_checklist_signed"],
            effective_values={},
        )
        score, notes = compute_reliability_indicator(analysis, docs_count=0)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)
        self.assertGreater(len(notes), 0)
        self.assertIn("not a statistical probability", RELIABILITY_DISCLAIMER.lower())


if __name__ == "__main__":
    unittest.main()
