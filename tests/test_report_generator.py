import unittest

import pymupdf

from src.ai_extractor import extract_evidence_from_documents
from src.analyzer import analyze_evidence, compute_effective_values, resolve_conflict
from src.audit import build_audit_record
from src.decision_engine import evaluate_permit_decision
from src.extractor import load_sample_case
from src.models import init_case_summary
from src.report_generator import generate_audit_pdf


class TestReportGenerator(unittest.TestCase):
    def test_generate_audit_pdf_contains_all_sections_and_valid_header(self) -> None:
        docs = load_sample_case("conflict_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)
        analysis.conflicts[0] = resolve_conflict(
            analysis.conflicts[0],
            analysis.conflicts[0].items[1].evidence_id,
            "Venue confirmation letter overrides application date.",
        )
        analysis.effective_values = compute_effective_values(items, analysis.conflicts)

        summary = init_case_summary()
        summary.documents_count = len(docs)
        summary.evidence_count = len(items)
        decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))
        summary.decision_status = decision.outcome
        summary.reliability_pct = decision.reliability_pct

        record = build_audit_record(
            summary, docs, items, analysis, decision, audit_id="AUD-PDFTEST"
        )
        pdf_bytes = generate_audit_pdf(record)

        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
            full_text = "\n".join(page.get_text("text") for page in pdf)

        self.assertIn("AUD-PDFTEST", full_text)
        self.assertIn("NEEDS REVIEW", full_text)
        self.assertIn("RULE-3", full_text)
        self.assertIn("Venue confirmation letter overrides application date.", full_text)
        self.assertIn("application_form.txt", full_text)

    def test_generate_audit_pdf_paginates_long_evidence_appendix(self) -> None:
        docs = load_sample_case("clean_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        # Duplicate items to force multi-page pagination cleanly.
        many_items = items * 8
        analysis = analyze_evidence(items)
        summary = init_case_summary()
        decision = evaluate_permit_decision(analysis, many_items, docs_count=len(docs))
        record = build_audit_record(
            summary, docs, many_items, analysis, decision, audit_id="AUD-MULTIPAGE"
        )

        pdf_bytes = generate_audit_pdf(record)
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
            self.assertGreaterEqual(len(pdf), 2)


if __name__ == "__main__":
    unittest.main()
