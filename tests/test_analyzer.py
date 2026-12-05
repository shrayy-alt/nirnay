import unittest

from src.ai_extractor import extract_evidence_from_documents
from src.analyzer import (
    analyze_evidence,
    compute_effective_values,
    detect_conflicts,
    detect_missing_fields,
    resolve_conflict,
)
from src.extractor import load_sample_case
from src.models import EvidenceItem


class TestAnalyzer(unittest.TestCase):
    def test_clean_permit_has_no_conflicts_and_no_missing_fields(self) -> None:
        items, _ = extract_evidence_from_documents(load_sample_case("clean_permit"), api_key="")
        result = analyze_evidence(items)
        self.assertEqual(result.conflicts, [])
        self.assertEqual(result.missing_fields, [])
        self.assertEqual(result.effective_values["expected_attendees"], 35)
        self.assertEqual(result.effective_values["venue_capacity"], 50)

    def test_conflict_permit_detects_event_date_conflict_and_omits_unresolved_value(self) -> None:
        items, _ = extract_evidence_from_documents(load_sample_case("conflict_permit"), api_key="")
        result = analyze_evidence(items)
        self.assertEqual(len(result.conflicts), 1)
        self.assertEqual(result.conflicts[0].field, "event_date")
        self.assertEqual(result.missing_fields, [])
        self.assertNotIn("event_date", result.effective_values)

    def test_incomplete_permit_detects_all_missing_required_fields(self) -> None:
        items, _ = extract_evidence_from_documents(load_sample_case("incomplete_permit"), api_key="")
        result = analyze_evidence(items)
        self.assertEqual(result.conflicts, [])
        self.assertEqual(
            result.missing_fields,
            [
                "expected_attendees",
                "venue_capacity",
                "safety_checklist_signed",
                "liability_waiver_acknowledged",
            ],
        )

    def test_conditional_quiet_hours_flagged_missing_only_when_amplified_audio_true(self) -> None:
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
        ]
        missing = detect_missing_fields(items)
        self.assertEqual(missing, ["quiet_hours_compliant"])

    def test_whitespace_and_case_differences_do_not_trigger_false_conflict(self) -> None:
        items = [
            EvidenceItem("EV-1", "a.txt", 1, "Venue: Cedar Hall", "venue_name", "Cedar Community Hall", "a.txt — Page 1"),
            EvidenceItem("EV-2", "b.txt", 1, "Venue: cedar hall", "venue_name", " cedar community hall ", "b.txt — Page 1"),
        ]
        self.assertEqual(detect_conflicts(items), [])

    def test_resolve_conflict_validates_inputs_and_updates_effective_values(self) -> None:
        items, _ = extract_evidence_from_documents(load_sample_case("conflict_permit"), api_key="")
        result = analyze_evidence(items)
        conflict = result.conflicts[0]

        with self.assertRaises(ValueError):
            resolve_conflict(conflict, "EV-999", "Invalid ID")
        with self.assertRaises(ValueError):
            resolve_conflict(conflict, conflict.items[1].evidence_id, "   ")

        chosen = conflict.items[1]
        resolved = resolve_conflict(conflict, chosen.evidence_id, "Venue letter is authoritative.")
        self.assertTrue(resolved.resolved)
        self.assertEqual(resolved.chosen_evidence_id, chosen.evidence_id)
        self.assertEqual(resolved.resolution_note, "Venue letter is authoritative.")

        effective = compute_effective_values(items, [resolved])
        self.assertEqual(effective["event_date"], chosen.value)


if __name__ == "__main__":
    unittest.main()
