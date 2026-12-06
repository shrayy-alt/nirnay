"""PDF audit report generator for Nirnay using PyMuPDF."""

import textwrap
from typing import Any

import pymupdf

PAGE_WIDTH = 595.0
PAGE_HEIGHT = 842.0
LEFT_MARGIN = 48.0
BOTTOM_LIMIT = 780.0


class _PdfWriter:
    """Simple A4 pagination helper for writing clean, wrapped audit sections."""

    def __init__(self) -> None:
        self.doc = pymupdf.open()
        self.page = self.doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
        self.y = 52.0

    def _ensure_space(self, needed: float) -> None:
        if self.y + needed > BOTTOM_LIMIT:
            self.page = self.doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
            self.y = 52.0

    def add_heading(self, text: str, size: float = 13.0) -> None:
        self._ensure_space(28.0)
        self.y += 6.0
        self.page.insert_text(
            (LEFT_MARGIN, self.y),
            text,
            fontsize=size,
            fontname="helv",
            color=(0.06, 0.09, 0.16),
        )
        self.y += 6.0
        self.page.draw_line(
            (LEFT_MARGIN, self.y),
            (PAGE_WIDTH - LEFT_MARGIN, self.y),
            color=(0.89, 0.91, 0.94),
            width=0.8,
        )
        self.y += 14.0

    def add_lines(
        self,
        text: str,
        size: float = 10.0,
        indent: float = 0.0,
        width_chars: int = 86,
        color: tuple[float, float, float] = (0.12, 0.16, 0.23),
    ) -> None:
        wrapped = textwrap.wrap(str(text), width=width_chars) or [""]
        line_height = size * 1.4
        for line in wrapped:
            self._ensure_space(line_height)
            self.page.insert_text(
                (LEFT_MARGIN + indent, self.y),
                line,
                fontsize=size,
                fontname="helv",
                color=color,
            )
            self.y += line_height

    def to_bytes(self) -> bytes:
        try:
            return self.doc.tobytes()
        finally:
            self.doc.close()


def generate_audit_pdf(record: dict[str, Any]) -> bytes:
    """Build a complete, multi-section PDF audit report from an audit record dict."""
    writer = _PdfWriter()

    writer.add_heading("Nirnay — Complete Decision Audit Report", size=16.0)
    writer.add_lines(f"Audit ID: {record.get('audit_id', 'UNSAVED')}")
    writer.add_lines(f"Timestamp (UTC): {record.get('timestamp', '')}")
    writer.add_lines(
        f"Case ID: {record.get('case_id', '')} | Scenario: {record.get('scenario_name', '')}"
    )

    docs = record.get("source_provenance", [])
    writer.add_lines(f"Documents Analyzed ({len(docs)}):")
    if docs:
        for doc in docs:
            writer.add_lines(
                f"- {doc.get('doc_id', '')}: {doc.get('filename', '')} "
                f"({doc.get('page_count', 1)} page(s), {doc.get('total_chars', 0)} chars)",
                indent=12.0,
            )
    else:
        writer.add_lines("- None recorded", indent=12.0)

    writer.add_heading("Final Decision & Reliability")
    writer.add_lines(f"Outcome: {record.get('decision_generated', 'Pending')}", size=11.5)
    writer.add_lines(f"Explanation: {record.get('explanation', '')}")

    conf = record.get("confidence_indicator", {})
    rel_pct = conf.get("reliability_pct")
    writer.add_lines(
        f"Reliability Indicator: {rel_pct if rel_pct is not None else 'N/A'}%"
    )
    if conf.get("label"):
        writer.add_lines(str(conf["label"]), size=9.0, color=(0.28, 0.33, 0.41))
    for note in conf.get("uncertainty_notes", []):
        writer.add_lines(f"- {note}", indent=12.0)

    writer.add_heading("Deterministic Rule Trace")
    rules = record.get("rules_applied", [])
    if rules:
        for rule in rules:
            status = "PASS" if rule.get("passed") else "FAIL"
            writer.add_lines(
                f"[{status}] {rule.get('rule_id', '')}: {rule.get('rule_name', '')} — {rule.get('detail', '')}"
            )
    else:
        writer.add_lines("No rule checks recorded.")

    writer.add_heading("Conflicts, Resolutions & Missing Information")
    conflicts = record.get("conflicting_evidence", [])
    resolutions = {
        res.get("conflict_id"): res for res in record.get("human_resolutions", [])
    }
    if conflicts:
        for conflict in conflicts:
            cid = conflict.get("conflict_id", "")
            status = "Resolved" if conflict.get("resolved") else "Unresolved"
            writer.add_lines(f"{cid} ({conflict.get('field', '')}) — {status}")
            for item in conflict.get("competing_items", []):
                writer.add_lines(
                    f"* {item.get('evidence_id', '')}: {item.get('value', '')} "
                    f"[{item.get('source_reference', '')}]",
                    indent=12.0,
                )
            if cid in resolutions:
                res = resolutions[cid]
                writer.add_lines(
                    f"Resolution: chose {res.get('chosen_evidence_id', '')} — "
                    f"{res.get('resolution_note', '')}",
                    indent=12.0,
                )
    else:
        writer.add_lines("No cross-document conflicts detected.")

    missing = record.get("missing_information", [])
    if missing:
        writer.add_lines("Missing Required Fields: " + ", ".join(missing))
    else:
        writer.add_lines("Missing Required Fields: None")

    writer.add_heading("Extracted Evidence Appendix")
    evidence_items = record.get("evidence_considered", [])
    if evidence_items:
        for item in evidence_items:
            writer.add_lines(
                f"{item.get('evidence_id', '')} | {item.get('field', '')} = "
                f"{item.get('value', '')} | {item.get('source_reference', '')}"
            )
            if item.get("extracted_statement"):
                writer.add_lines(
                    f"Quote: {item['extracted_statement']}",
                    size=9.0,
                    indent=12.0,
                    color=(0.28, 0.33, 0.41),
                )
    else:
        writer.add_lines("No extracted evidence items recorded.")

    return writer.to_bytes()
