"""Deterministic rule-based decision engine and reliability indicator for Nirnay."""

from src.models import (
    AnalysisResult,
    DecisionResult,
    EvidenceItem,
    PERMIT_SCHEMA_FIELDS,
    RuleCheck,
)

RELIABILITY_DISCLAIMER = (
    "Heuristic Evidence Reliability Indicator (reflects completeness, "
    "corroboration, and consistency — not a statistical probability)."
)

REQUIRED_FIELD_COUNT = sum(
    1 for item in PERMIT_SCHEMA_FIELDS if item["required"] == "Yes"
)


def compute_reliability_indicator(
    analysis: AnalysisResult,
    docs_count: int,
) -> tuple[int, list[str]]:
    """Compute a 0-100 heuristic reliability score and plain-English uncertainty notes."""
    notes: list[str] = []

    present_ratio = max(
        0.0, (REQUIRED_FIELD_COUNT - len(analysis.missing_fields)) / REQUIRED_FIELD_COUNT
    )
    completeness_pts = 60.0 * present_ratio
    if analysis.missing_fields:
        notes.append(
            f"{len(analysis.missing_fields)} required field(s) missing: "
            + ", ".join(analysis.missing_fields)
            + "."
        )

    if docs_count >= 2:
        coverage_pts = 20.0
    elif docs_count == 1:
        coverage_pts = 10.0
        notes.append("Single source document provided; cross-document corroboration unavailable.")
    else:
        coverage_pts = 0.0
        notes.append("No source documents attached.")

    unresolved = sum(1 for c in analysis.conflicts if not c.resolved)
    resolved = sum(1 for c in analysis.conflicts if c.resolved)
    consistency_pts = max(0.0, 20.0 - (15.0 * unresolved) - (5.0 * resolved))

    if unresolved > 0:
        notes.append(
            f"{unresolved} unresolved cross-document conflict(s) reduce evidence consistency."
        )
    if resolved > 0:
        notes.append(
            f"{resolved} conflict(s) relied on manual reviewer resolution."
        )

    score = max(0, min(100, round(completeness_pts + coverage_pts + consistency_pts)))
    return score, notes


def evaluate_permit_decision(
    analysis: AnalysisResult,
    evidence_items: list[EvidenceItem],
    docs_count: int = 1,
) -> DecisionResult:
    """Evaluate deterministic Community Workshop Permit rules and explain the outcome."""
    values = analysis.effective_values
    unresolved_conflicts = [c for c in analysis.conflicts if not c.resolved]

    missing_ok = len(analysis.missing_fields) == 0
    rule_1 = RuleCheck(
        rule_id="RULE-1",
        rule_name="Required Fields Complete",
        passed=missing_ok,
        detail=(
            "All required permit fields are present."
            if missing_ok
            else f"Missing required fields: {', '.join(analysis.missing_fields)}."
        ),
    )

    conflicts_ok = len(unresolved_conflicts) == 0
    rule_2 = RuleCheck(
        rule_id="RULE-2",
        rule_name="No Unresolved Conflicts",
        passed=conflicts_ok,
        detail=(
            "Zero unresolved cross-document conflicts."
            if conflicts_ok
            else f"{len(unresolved_conflicts)} conflict(s) remain unresolved."
        ),
    )

    attendees = values.get("expected_attendees")
    capacity = values.get("venue_capacity")
    if isinstance(attendees, int) and isinstance(capacity, int):
        capacity_ok = attendees <= capacity
        capacity_detail = (
            f"Expected attendees ({attendees}) <= venue capacity ({capacity})."
            if capacity_ok
            else f"Expected attendees ({attendees}) exceed venue capacity ({capacity})."
        )
    else:
        capacity_ok = False
        capacity_detail = "Attendee count or venue capacity unavailable."
    rule_3 = RuleCheck(
        rule_id="RULE-3",
        rule_name="Venue Capacity Limit",
        passed=capacity_ok,
        detail=capacity_detail,
    )

    safety_ok = values.get("safety_checklist_signed") is True
    rule_4 = RuleCheck(
        rule_id="RULE-4",
        rule_name="Safety Checklist Signed",
        passed=safety_ok,
        detail=(
            "First-aid and fire-exit safety checklist is signed."
            if safety_ok
            else "Safety checklist is not confirmed as signed."
        ),
    )

    waiver_ok = values.get("liability_waiver_acknowledged") is True
    rule_5 = RuleCheck(
        rule_id="RULE-5",
        rule_name="Liability Waiver Acknowledged",
        passed=waiver_ok,
        detail=(
            "Community space liability waiver is acknowledged."
            if waiver_ok
            else "Liability waiver acknowledgement is missing or unconfirmed."
        ),
    )

    amplified = values.get("amplified_audio") is True
    if not amplified:
        quiet_ok = True
        quiet_detail = "Amplified audio not requested; quiet hours check passed."
    else:
        quiet_ok = values.get("quiet_hours_compliant") is True
        quiet_detail = (
            "Amplified audio complies with community quiet hours."
            if quiet_ok
            else "Amplified audio requested without confirmed quiet-hours compliance."
        )
    rule_6 = RuleCheck(
        rule_id="RULE-6",
        rule_name="Quiet Hours Compliance",
        passed=quiet_ok,
        detail=quiet_detail,
    )

    checks = [rule_1, rule_2, rule_3, rule_4, rule_5, rule_6]
    failed_review_rules = [r for r in checks[1:] if not r.passed]

    if not rule_1.passed:
        outcome = "INSUFFICIENT EVIDENCE"
        explanation = (
            "Permit cannot be evaluated because required evidence is missing: "
            + ", ".join(analysis.missing_fields)
            + "."
        )
    elif failed_review_rules:
        outcome = "NEEDS REVIEW"
        reasons = "; ".join(r.detail.rstrip(".") for r in failed_review_rules) + "."
        explanation = f"Manual review required: {reasons}"
    else:
        outcome = "APPROVE"
        explanation = (
            "All required Community Workshop Permit fields are verified with zero "
            "unresolved conflicts and all safety and capacity checks passed."
        )

    reliability_pct, uncertainty_notes = compute_reliability_indicator(analysis, docs_count)
    supporting_ids = [item.evidence_id for item in evidence_items]

    return DecisionResult(
        outcome=outcome,
        explanation=explanation,
        rule_checks=checks,
        reliability_pct=reliability_pct,
        reliability_label=RELIABILITY_DISCLAIMER,
        uncertainty_notes=uncertainty_notes,
        supporting_evidence_ids=supporting_ids,
    )
