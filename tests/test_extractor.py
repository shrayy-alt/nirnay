import unittest

import pymupdf

from src.extractor import (
    SAMPLE_CASES,
    extract_document,
    extract_pdf,
    extract_txt,
    load_sample_case,
)


def _make_two_page_pdf_bytes() -> bytes:
    """Create a real 2-page PDF in memory for testing PyMuPDF provenance."""
    pdf = pymupdf.open()
    page1 = pdf.new_page()
    page1.insert_text((72, 72), "Applicant Name: Priya Nair")
    page2 = pdf.new_page()
    page2.insert_text((72, 72), "Venue Capacity: 50")
    data = pdf.tobytes()
    pdf.close()
    return data


class TestExtractor(unittest.TestCase):
    def test_extract_txt_preserves_filename_and_decodes_bad_bytes(self) -> None:
        raw = b"Applicant: Priya Nair\xff\nAttendees: 35"
        doc = extract_txt(raw, "notes.txt", doc_id="DOC-1")
        self.assertEqual(doc.doc_id, "DOC-1")
        self.assertEqual(doc.filename, "notes.txt")
        self.assertEqual(doc.file_type, "txt")
        self.assertEqual(len(doc.pages), 1)
        self.assertEqual(doc.pages[0].page_number, 1)
        self.assertIn("Applicant: Priya Nair", doc.pages[0].text)
        self.assertGreater(doc.total_chars, 0)

    def test_extract_txt_handles_empty_file(self) -> None:
        doc = extract_txt(b"", "empty.txt", doc_id="DOC-2")
        self.assertEqual(len(doc.pages), 1)
        self.assertEqual(doc.pages[0].text, "")
        self.assertEqual(doc.total_chars, 0)

    def test_extract_pdf_preserves_multipage_provenance(self) -> None:
        pdf_bytes = _make_two_page_pdf_bytes()
        doc = extract_pdf(pdf_bytes, "permit.pdf", doc_id="DOC-3")
        self.assertEqual(doc.file_type, "pdf")
        self.assertEqual(len(doc.pages), 2)
        self.assertEqual(doc.pages[0].page_number, 1)
        self.assertIn("Priya Nair", doc.pages[0].text)
        self.assertEqual(doc.pages[1].page_number, 2)
        self.assertIn("Venue Capacity: 50", doc.pages[1].text)

    def test_extract_document_rejects_unsupported_and_corrupted_files(self) -> None:
        with self.assertRaises(ValueError):
            extract_document(b"hello", "notes.docx")
        with self.assertRaises(ValueError):
            extract_document(b"not a real pdf", "broken.PDF")

    def test_extract_document_dispatches_case_insensitively(self) -> None:
        doc = extract_document(b"Workshop: Solar", "INFO.TXT", doc_id="DOC-4")
        self.assertEqual(doc.file_type, "txt")
        self.assertEqual(doc.pages[0].text, "Workshop: Solar")

    def test_load_sample_case_loads_all_three_bundled_cases(self) -> None:
        self.assertEqual(
            set(SAMPLE_CASES.keys()),
            {"clean_permit", "conflict_permit", "incomplete_permit"},
        )
        self.assertEqual(len(load_sample_case("clean_permit")), 2)
        self.assertEqual(len(load_sample_case("conflict_permit")), 2)
        self.assertEqual(len(load_sample_case("incomplete_permit")), 1)
        with self.assertRaises(ValueError):
            load_sample_case("unknown_case")


if __name__ == "__main__":
    unittest.main()
