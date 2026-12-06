"""Claude API evidence extraction and offline sample-case fallback for Nirnay."""

import json
import os
import re
from typing import Any

import anthropic
from dotenv import load_dotenv

from src.extractor import SAMPLE_CASES, load_sample_case
from src.models import EvidenceItem, ExtractedDocument, PERMIT_SCHEMA_FIELDS

DEFAULT_CLAUDE_MODEL = "claude-sonnet-5-5"
PLACEHOLDER_KEYS = {"", "your-claude-api-key-here"}

FIELD_TYPES: dict[str, str] = {
    str(item["field"]): str(item["type"]) for item in PERMIT_SCHEMA_FIELDS
}

# Deterministic fixture-backed evidence for bundled sample_docs when offline.
SAMPLE_FIXTURES: dict[str, list[tuple[str, int, str, str, str | int | bool]]] = {
    "clean_permit": [
        ("application_form.txt", 1, "Applicant Name: Priya Nair", "applicant_name", "Priya Nair"),
        (
            "application_form.txt",
            1,
            "Workshop Title: Neighborhood Solar Lantern Workshop",
            "workshop_title",
            "Neighborhood Solar Lantern Workshop",
        ),
        ("application_form.txt", 1, "Proposed Event Date: 2026-04-18", "event_date", "2026-04-18"),
        ("application_form.txt", 1, "Requested Venue: Cedar Community Hall", "venue_name", "Cedar Community Hall"),
        ("application_form.txt", 1, "Expected Attendees: 35", "expected_attendees", 35),
        ("application_form.txt", 1, "Amplified Audio Requested: No", "amplified_audio", False),
        (
            "application_form.txt",
            1,
            "Safety Checklist Signed (First-Aid & Fire Exit): Yes",
            "safety_checklist_signed",
            True,
        ),
        (
            "application_form.txt",
            1,
            "Liability Waiver Acknowledged: Yes",
            "liability_waiver_acknowledged",
            True,
        ),
        ("venue_confirmation.txt", 1, "Venue Name: Cedar Community Hall", "venue_name", "Cedar Community Hall"),
        ("venue_confirmation.txt", 1, "Confirmed Booking Date: 2026-04-18", "event_date", "2026-04-18"),
        ("venue_confirmation.txt", 1, "Maximum Venue Capacity: 50 attendees", "venue_capacity", 50),
    ],
    "conflict_permit": [
        ("application_form.txt", 1, "Applicant Name: Rohan Mehta", "applicant_name", "Rohan Mehta"),
        (
            "application_form.txt",
            1,
            "Workshop Title: Weekend Pottery & Clay Studio",
            "workshop_title",
            "Weekend Pottery & Clay Studio",
        ),
        ("application_form.txt", 1, "Proposed Event Date: 2026-05-10", "event_date", "2026-05-10"),
        ("application_form.txt", 1, "Requested Venue: Oakridge Annex", "venue_name", "Oakridge Annex"),
        ("application_form.txt", 1, "Expected Attendees: 65", "expected_attendees", 65),
        (
            "application_form.txt",
            1,
            "Amplified Audio Requested: Yes (demo microphone)",
            "amplified_audio",
            True,
        ),
        (
            "application_form.txt",
            1,
            "Quiet Hours Compliant (Ends before 20:00): Yes",
            "quiet_hours_compliant",
            True,
        ),
        (
            "application_form.txt",
            1,
            "Safety Checklist Signed (First-Aid & Fire Exit): Yes",
            "safety_checklist_signed",
            True,
        ),
        (
            "application_form.txt",
            1,
            "Liability Waiver Acknowledged: Yes",
            "liability_waiver_acknowledged",
            True,
        ),
        ("venue_confirmation.txt", 1, "Venue Name: Oakridge Annex", "venue_name", "Oakridge Annex"),
        ("venue_confirmation.txt", 1, "Confirmed Booking Date: 2026-05-12", "event_date", "2026-05-12"),
        ("venue_confirmation.txt", 1, "Maximum Venue Capacity: 45 attendees", "venue_capacity", 45),
    ],
    "incomplete_permit": [
        ("application_form.txt", 1, "Applicant Name: Meera Kapoor", "applicant_name", "Meera Kapoor"),
        (
            "application_form.txt",
            1,
            "Workshop Title: Community Bike Repair Clinic",
            "workshop_title",
            "Community Bike Repair Clinic",
        ),
        ("application_form.txt", 1, "Proposed Event Date: 2026-06-02", "event_date", "2026-06-02"),
        ("application_form.txt", 1, "Requested Venue: Maple Courtyard", "venue_name", "Maple Courtyard"),
        ("application_form.txt", 1, "Amplified Audio Requested: No", "amplified_audio", False),
    ],
}


def has_configured_api_key(api_key: str | None = None) -> bool:
    """Return True when a non-placeholder Anthropic API key is available."""
    load_dotenv()
    resolved = (api_key if api_key is not None else os.getenv("ANTHROPIC_API_KEY", "")).strip()
    return resolved not in PLACEHOLDER_KEYS


def _normalize_value(field: str, raw_val: Any) -> str | int | bool:
    """Normalize extracted JSON values to match the Community Workshop Permit schema."""
    expected_type = FIELD_TYPES[field]
    if expected_type == "int":
        if isinstance(raw_val, bool):
            raise ValueError(f"Invalid integer value '{raw_val}' for field '{field}'.")
        if isinstance(raw_val, (int, float)):
            return int(raw_val)
        match = re.search(r"-?\d+", str(raw_val))
        if not match:
            raise ValueError(f"Invalid integer value '{raw_val}' for field '{field}'.")
        return int(match.group(0))
    if expected_type == "bool":
        if isinstance(raw_val, bool):
            return raw_val
        normalized = str(raw_val).strip().lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0"}:
            return False
        raise ValueError(f"Invalid boolean value '{raw_val}' for field '{field}'.")
    return str(raw_val).strip()


def _strip_code_fences(raw_text: str) -> str:
    """Remove optional ```json ... ``` markdown wrappers around JSON output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def parse_claude_response(
    raw_text: str,
    doc: ExtractedDocument,
    start_index: int = 1,
) -> list[EvidenceItem]:
    """Parse Claude JSON output into validated EvidenceItem records with provenance."""
    try:
        parsed = json.loads(_strip_code_fences(raw_text))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Claude returned invalid JSON for '{doc.filename}': {exc}") from exc

    if isinstance(parsed, dict):
        list_values = [v for v in parsed.values() if isinstance(v, list)]
        if len(list_values) == 1:
            parsed = list_values[0]

    if not isinstance(parsed, list):
        raise ValueError(f"Expected a JSON list of evidence items for '{doc.filename}'.")

    items: list[EvidenceItem] = []
    next_id = start_index
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        field = str(entry.get("field", "")).strip()
        if field not in FIELD_TYPES or entry.get("value") is None:
            continue

        raw_page = entry.get("page_number")
        if raw_page is None:
            page_num = 1
        elif isinstance(raw_page, (int, float)):
            page_num = max(1, int(raw_page))
        else:
            page_match = re.search(r"\d+", str(raw_page))
            page_num = max(1, int(page_match.group(0)) if page_match else 1)
        statement = str(entry.get("extracted_statement", "")).strip()
        value = _normalize_value(field, entry["value"])
        items.append(
            EvidenceItem(
                evidence_id=f"EV-{next_id}",
                source_document=doc.filename,
                page_number=page_num,
                extracted_statement=statement,
                field=field,
                value=value,
                source_reference=f"{doc.filename} — Page {page_num}",
            )
        )
        next_id += 1
    return items


def _build_extraction_prompt(doc: ExtractedDocument) -> str:
    """Build a structured JSON extraction prompt for a single document."""
    schema_lines = "\n".join(
        f"- {item['field']} ({item['type']}): {item['description']}"
        for item in PERMIT_SCHEMA_FIELDS
    )
    pages_text = "\n\n".join(
        f"--- Page {page.page_number} ---\n{page.text}" for page in doc.pages
    )
    return (
        "Extract evidence for a Community Workshop Permit from the document below.\n"
        "Return ONLY a JSON array of objects with keys: "
        '"field", "value", "extracted_statement", "page_number".\n'
        "Only include fields explicitly stated in the text. Do not guess missing fields.\n\n"
        f"Allowed fields:\n{schema_lines}\n\n"
        f"Document ({doc.filename}):\n{pages_text}"
    )


def _extract_sample_fallback(docs: list[ExtractedDocument]) -> list[EvidenceItem] | None:
    """Return deterministic fixture evidence when docs match a bundled sample case."""
    loaded_sig = [(d.filename, tuple(p.text for p in d.pages)) for d in docs]
    for case_key in SAMPLE_CASES:
        sample_docs = load_sample_case(case_key)
        sample_sig = [(d.filename, tuple(p.text for p in d.pages)) for d in sample_docs]
        if loaded_sig == sample_sig:
            return [
                EvidenceItem(
                    evidence_id=f"EV-{idx}",
                    source_document=filename,
                    page_number=page_num,
                    extracted_statement=statement,
                    field=field,
                    value=value,
                    source_reference=f"{filename} — Page {page_num}",
                )
                for idx, (filename, page_num, statement, field, value) in enumerate(
                    SAMPLE_FIXTURES[case_key], start=1
                )
            ]
    return None


def extract_evidence_from_documents(
    docs: list[ExtractedDocument],
    api_key: str | None = None,
    client: Any | None = None,
) -> tuple[list[EvidenceItem], str]:
    """Extract structured EvidenceItem records via Claude API or offline sample fallback."""
    if not docs:
        raise ValueError("No documents provided for evidence extraction.")

    load_dotenv()
    resolved_key = (api_key if api_key is not None else os.getenv("ANTHROPIC_API_KEY", "")).strip()

    if client is None and has_configured_api_key(resolved_key):
        client = anthropic.Anthropic(api_key=resolved_key)

    if client is not None:
        all_items: list[EvidenceItem] = []
        for doc in docs:
            try:
                response = client.messages.create(
                    model=DEFAULT_CLAUDE_MODEL,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": _build_extraction_prompt(doc)}],
                )
                raw_text = response.content[0].text
            except Exception as exc:
                raise ValueError(f"Claude API extraction failed for '{doc.filename}': {exc}") from exc
            all_items.extend(
                parse_claude_response(raw_text, doc, start_index=len(all_items) + 1)
            )
        return all_items, "claude"

    fallback_items = _extract_sample_fallback(docs)
    if fallback_items is not None:
        return fallback_items, "sample_fallback"

    raise ValueError(
        "ANTHROPIC_API_KEY is required to extract evidence from custom uploaded documents. "
        "Add it to .env or load a bundled sample case."
    )
