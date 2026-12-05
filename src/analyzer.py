"""Conflict detection, conflict resolution, and missing-evidence analysis for Nirnay."""

from collections import defaultdict

from src.models import (
    AnalysisResult,
    Conflict,
    EvidenceItem,
    PERMIT_SCHEMA_FIELDS,
)


def _comparison_key(value: str | int | bool) -> tuple[str, object]:
    """Normalize a field value for conflict comparison without conflating bool and int."""
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, int):
        return ("int", value)
    return ("str", str(value).strip().lower())


def detect_conflicts(items: list[EvidenceItem]) -> list[Conflict]:
    """Detect fields where extracted evidence items report differing values."""
    grouped: dict[str, list[EvidenceItem]] = defaultdict(list)
    for item in items:
        grouped[item.field].append(item)

    conflicts: list[Conflict] = []
    for field, group in grouped.items():
        distinct_values = {_comparison_key(item.value) for item in group}
        if len(distinct_values) > 1:
            conflicts.append(
                Conflict(
                    conflict_id=f"CONF-{len(conflicts) + 1}",
                    field=field,
                    items=list(group),
                )
            )
    return conflicts


def detect_missing_fields(items: list[EvidenceItem]) -> list[str]:
    """Identify required and conditional permit fields missing from extracted evidence."""
    present_fields = {item.field for item in items}
    missing: list[str] = []

    for schema_entry in PERMIT_SCHEMA_FIELDS:
        field_name = str(schema_entry["field"])
        if schema_entry["required"] == "Yes" and field_name not in present_fields:
            missing.append(field_name)

    amplified_requested = any(
        item.field == "amplified_audio" and item.value is True for item in items
    )
    if amplified_requested and "quiet_hours_compliant" not in present_fields:
        missing.append("quiet_hours_compliant")

    return missing


def resolve_conflict(
    conflict: Conflict,
    chosen_evidence_id: str,
    resolution_note: str,
) -> Conflict:
    """Resolve a conflict by selecting one authoritative EvidenceItem and a note."""
    valid_ids = {item.evidence_id for item in conflict.items}
    if chosen_evidence_id not in valid_ids:
        raise ValueError(
            f"Evidence ID '{chosen_evidence_id}' does not belong to conflict '{conflict.conflict_id}'."
        )

    cleaned_note = resolution_note.strip()
    if not cleaned_note:
        raise ValueError("Please enter a brief justification note before resolving a conflict.")

    return Conflict(
        conflict_id=conflict.conflict_id,
        field=conflict.field,
        items=list(conflict.items),
        resolved=True,
        chosen_evidence_id=chosen_evidence_id,
        resolution_note=cleaned_note,
    )


def compute_effective_values(
    items: list[EvidenceItem],
    conflicts: list[Conflict],
) -> dict[str, str | int | bool]:
    """Compute effective field values from agreed evidence and resolved conflicts."""
    conflict_by_field = {conflict.field: conflict for conflict in conflicts}
    effective: dict[str, str | int | bool] = {}

    for item in items:
        if item.field in conflict_by_field:
            continue
        if item.field not in effective:
            effective[item.field] = item.value

    for conflict in conflicts:
        if conflict.resolved and conflict.chosen_evidence_id:
            chosen = next(
                (i for i in conflict.items if i.evidence_id == conflict.chosen_evidence_id),
                None,
            )
            if chosen is not None:
                effective[conflict.field] = chosen.value

    return effective


def analyze_evidence(items: list[EvidenceItem]) -> AnalysisResult:
    """Run conflict detection, missing-field detection, and effective-value resolution."""
    conflicts = detect_conflicts(items)
    missing_fields = detect_missing_fields(items)
    effective_values = compute_effective_values(items, conflicts)
    return AnalysisResult(
        conflicts=conflicts,
        missing_fields=missing_fields,
        effective_values=effective_values,
    )
