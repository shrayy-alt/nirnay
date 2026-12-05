"""Structured JSON audit trail builder for Nirnay."""

from datetime import datetime, timezone
import json
from typing import Any
import uuid

from src.models import (
    AnalysisResult,
    CaseSummary,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
)


def build_audit_record(
    case_summary: CaseSummary,
    documents: list[ExtractedDocument],
    evidence_items: list[EvidenceItem],
    analysis: AnalysisResult,
    decision: DecisionResult,
    audit_id: str | None = None,
) -> dict[str, Any]:
    """Build a complete, JSON-serializable audit record for one decision run."""
    resolved_id = audit_id or f"AUD-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now(timezone.utc).isoformat()

    source_provenance = [
        {
            "doc_id": doc.doc_id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "page_count": len(doc.pages),
            "total_chars": doc.total_chars,
        }
        for doc in documents
    ]

    evidence_considered = [
        {
            "evidence_id": item.evidence_id,
            "source_document": item.source_document,
            "page_number": item.page_number,
            "field": item.field,
            "value": item.value,
            "extracted_statement": item.extracted_statement,
            "source_reference": item.source_reference,
        }
        for item in evidence_items
    ]

    conflicting_evidence = [
        {
            "conflict_id": conflict.conflict_id,
            "field": conflict.field,
            "resolved": conflict.resolved,
            "competing_items": [
                {
                    "evidence_id": item.evidence_id,
                    "value": item.value,
                    "source_reference": item.source_reference,
                }
                for item in conflict.items
            ],
        }
        for conflict in analysis.conflicts
    ]

    human_resolutions = [
        {
            "conflict_id": conflict.conflict_id,
            "field": conflict.field,
            "chosen_evidence_id": conflict.chosen_evidence_id,
            "resolution_note": conflict.resolution_note,
        }
        for conflict in analysis.conflicts
        if conflict.resolved
    ]

    rules_applied = [
        {
            "rule_id": check.rule_id,
            "rule_name": check.rule_name,
            "passed": check.passed,
            "detail": check.detail,
        }
        for check in decision.rule_checks
    ]

    return {
        "audit_id": resolved_id,
        "timestamp": timestamp,
        "case_id": case_summary.case_id,
        "scenario_name": case_summary.scenario_name,
        "source_provenance": source_provenance,
        "evidence_considered": evidence_considered,
        "conflicting_evidence": conflicting_evidence,
        "human_resolutions": human_resolutions,
        "missing_information": list(analysis.missing_fields),
        "rules_applied": rules_applied,
        "decision_generated": decision.outcome,
        "explanation": decision.explanation,
        "confidence_indicator": {
            "reliability_pct": decision.reliability_pct,
            "label": decision.reliability_label,
            "uncertainty_notes": list(decision.uncertainty_notes),
        },
    }


def audit_record_to_json(record: dict[str, Any]) -> str:
    """Serialize an audit record dictionary as formatted UTF-8 JSON."""
    return json.dumps(record, indent=2, ensure_ascii=False)
