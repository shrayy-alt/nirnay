import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.ai_extractor import (
    extract_evidence_from_documents,
    has_configured_api_key,
    parse_claude_response,
)
from src.extractor import load_sample_case
from src.models import ExtractedDocument, PageText


class _FakeMessages:
    def __init__(self, response_text: str) -> None:
        self._response_text = response_text

    def create(self, **kwargs):  # type: ignore[no-untyped-def]
        return SimpleNamespace(content=[SimpleNamespace(text=self._response_text)])


class _FakeClaudeClient:
    def __init__(self, response_text: str) -> None:
        self.messages = _FakeMessages(response_text)


class TestAIExtractor(unittest.TestCase):
    def test_has_configured_api_key_ignores_empty_and_placeholder(self) -> None:
        with patch("src.ai_extractor.load_dotenv"), patch.dict(
            os.environ, {}, clear=True
        ):
            self.assertFalse(has_configured_api_key(None))
            self.assertFalse(has_configured_api_key(""))
            self.assertFalse(has_configured_api_key("your-claude-api-key-here"))
            self.assertTrue(has_configured_api_key("sk-ant-test-key-123"))

    def test_parse_claude_response_normalizes_types_and_strips_fences(self) -> None:
        doc = ExtractedDocument(
            doc_id="DOC-1",
            filename="form.pdf",
            file_type="pdf",
            pages=[PageText(1, "Expected Attendees: 35\nSafety Checklist Signed: Yes")],
            total_chars=52,
        )
        raw = """```json
        [
          {
            "field": "expected_attendees",
            "value": "35",
            "extracted_statement": "Expected Attendees: 35",
            "page_number": 1
          },
          {
            "field": "safety_checklist_signed",
            "value": "yes",
            "extracted_statement": "Safety Checklist Signed: Yes",
            "page_number": 1
          },
          {
            "field": "unknown_field",
            "value": "ignored",
            "extracted_statement": "ignored",
            "page_number": 1
          }
        ]
        ```"""
        items = parse_claude_response(raw, doc, start_index=1)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].evidence_id, "EV-1")
        self.assertEqual(items[0].value, 35)
        self.assertIsInstance(items[0].value, int)
        self.assertEqual(items[0].source_reference, "form.pdf — Page 1")
        self.assertEqual(items[1].evidence_id, "EV-2")
        self.assertIs(items[1].value, True)

    def test_parse_claude_response_raises_on_invalid_json(self) -> None:
        doc = ExtractedDocument("DOC-1", "a.txt", "txt", [PageText(1, "hi")], 2)
        with self.assertRaises(ValueError):
            parse_claude_response("not valid json", doc)

    def test_parse_claude_response_handles_null_page_number(self) -> None:
        doc = ExtractedDocument("DOC-1", "a.txt", "txt", [PageText(1, "Applicant Name: Ali")], 19)
        raw = '[{"field": "applicant_name", "value": "Ali", "extracted_statement": "Applicant Name: Ali", "page_number": null}]'
        items = parse_claude_response(raw, doc)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].page_number, 1)
        self.assertEqual(items[0].source_reference, "a.txt — Page 1")

    def test_extract_evidence_uses_injected_claude_client(self) -> None:
        doc = ExtractedDocument("DOC-1", "custom.txt", "txt", [PageText(1, "Applicant Name: Ali")], 19)
        fake_client = _FakeClaudeClient(
            '[{"field": "applicant_name", "value": "Ali", "extracted_statement": "Applicant Name: Ali", "page_number": 1}]'
        )
        items, mode = extract_evidence_from_documents([doc], client=fake_client)
        self.assertEqual(mode, "claude")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].field, "applicant_name")
        self.assertEqual(items[0].value, "Ali")

    def test_extract_evidence_sample_fallback_works_offline_for_bundled_cases(self) -> None:
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}, clear=False):
            for case_key in ("clean_permit", "conflict_permit", "incomplete_permit"):
                docs = load_sample_case(case_key)
                items, mode = extract_evidence_from_documents(docs, api_key="")
                self.assertEqual(mode, "sample_fallback")
                self.assertGreater(len(items), 0)
                self.assertTrue(all(item.evidence_id.startswith("EV-") for item in items))

    def test_extract_evidence_custom_doc_without_api_key_raises_value_error(self) -> None:
        custom = [ExtractedDocument("DOC-1", "my_upload.txt", "txt", [PageText(1, "hello")], 5)]
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}, clear=False):
            with self.assertRaises(ValueError):
                extract_evidence_from_documents(custom, api_key="")

    def test_parse_claude_response_handles_wrapped_dict_and_text_numbers(self) -> None:
        doc = ExtractedDocument("DOC-1", "custom.pdf", "pdf", [PageText(1, "Attendees: 35")], 13)
        raw = (
            '{"items": [{"field": "expected_attendees", "value": "35 attendees", '
            '"extracted_statement": "Attendees: 35", "page_number": "Page 2"}]}'
        )
        items = parse_claude_response(raw, doc)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].value, 35)
        self.assertEqual(items[0].page_number, 2)


if __name__ == "__main__":
    unittest.main()
