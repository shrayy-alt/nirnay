"""Rule-Based Decision Report view with semicircular reliability gauge for Nirnay."""

import html
import math

import pandas as pd
import streamlit as st

from src.audit import build_audit_record
from src.database import DEFAULT_DB_PATH, save_audit_record
from src.decision_engine import evaluate_permit_decision
from src.models import (
    AnalysisResult,
    CaseSummary,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
    evidence_as_records,
)
from src.report_generator import generate_audit_pdf
from views.common import navigate_to

GAUGE_SEGMENTS: tuple[tuple[int, int, str], ...] = (
    (0, 20, "#EF4444"),
    (20, 40, "#F97316"),
    (40, 60, "#EAB308"),
    (60, 80, "#84CC16"),
    (80, 100, "#16A34A"),
)


def _polar_point(cx: float, cy: float, radius: float, pct: float) -> tuple[float, float]:
    """Convert a 0-100 percentage along a top 180-degree arc to SVG (x, y)."""
    angle_rad = math.radians(180.0 - (pct / 100.0) * 180.0)
    return (
        cx + radius * math.cos(angle_rad),
        cy - radius * math.sin(angle_rad),
    )


def build_reliability_gauge_svg(reliability_pct: int) -> str:
    """Build a crisp 180-degree semicircular SVG reliability meter (0-100%)."""
    pct = max(0, min(100, int(reliability_pct)))
    cx, cy, radius = 140.0, 118.0, 86.0

    arcs: list[str] = []
    for start_pct, end_pct, color in GAUGE_SEGMENTS:
        x0, y0 = _polar_point(cx, cy, radius, start_pct)
        x1, y1 = _polar_point(cx, cy, radius, end_pct)
        arcs.append(
            f'<path d="M {x0:.2f} {y0:.2f} A {radius:.1f} {radius:.1f} 0 0 1 {x1:.2f} {y1:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="20" stroke-linecap="butt" />'
        )

    ticks: list[str] = []
    for tick in range(0, 101, 10):
        tx0, ty0 = _polar_point(cx, cy, 69.0, tick)
        tx1, ty1 = _polar_point(cx, cy, 75.0, tick)
        ticks.append(
            f'<line x1="{tx0:.2f}" y1="{ty0:.2f}" x2="{tx1:.2f}" y2="{ty1:.2f}" '
            f'stroke="#64748B" stroke-width="1.5" />'
        )
        if tick % 20 == 0:
            lx, ly = _polar_point(cx, cy, 106.0, tick)
            ticks.append(
                f'<text x="{lx:.2f}" y="{ly + 3:.2f}" text-anchor="middle" '
                f'font-size="10" fill="#64748B" font-family="sans-serif">{tick}</text>'
            )

    angle_rad = math.radians(180.0 - (pct / 100.0) * 180.0)
    tip_x = cx + 66.0 * math.cos(angle_rad)
    tip_y = cy - 66.0 * math.sin(angle_rad)
    perp_x = 4.5 * math.sin(angle_rad)
    perp_y = 4.5 * math.cos(angle_rad)
    base1_x, base1_y = cx - perp_x, cy - perp_y
    base2_x, base2_y = cx + perp_x, cy + perp_y

    needle = (
        f'<polygon points="{base1_x:.2f},{base1_y:.2f} {tip_x:.2f},{tip_y:.2f} '
        f'{base2_x:.2f},{base2_y:.2f}" fill="#0F172A" />'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="#0F172A" />'
    )

    return (
        '<div style="display:flex; justify-content:center; margin:0.5rem 0;">'
        '<svg viewBox="0 0 280 180" width="280" height="180" '
        'role="img" aria-label="Evidence Reliability Meter">'
        + "".join(arcs)
        + "".join(ticks)
        + needle
        + f'<text x="140" y="152" text-anchor="middle" font-size="28" font-weight="700" '
        f'fill="#0F172A" font-family="sans-serif">{pct}%</text>'
        + '<text x="140" y="170" text-anchor="middle" font-size="11" font-weight="600" '
        'letter-spacing="1.5" fill="#64748B" font-family="sans-serif">RELIABILITY</text>'
        + "</svg></div>"
    )


def apply_decision_result(
    decision: DecisionResult,
    case_summary: CaseSummary,
) -> None:
    """Store decision output and update active CaseSummary status and reliability."""
    st.session_state["decision_result"] = decision
    st.session_state["last_audit_id"] = None
    case_summary.decision_status = decision.outcome
    case_summary.reliability_pct = decision.reliability_pct


def render(case_summary: CaseSummary) -> None:
    """Render decision hero, semicircular reliability meter, PDF download, and trace."""
    st.header("Decision Report")
    st.caption(f"Case {case_summary.case_id} — {case_summary.scenario_name}")

    analysis: AnalysisResult | None = st.session_state.get("analysis_result")
    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    documents: list[ExtractedDocument] = st.session_state.get("documents", [])

    if analysis is None:
        st.info("No conflict & missing-field analysis yet. Run Conflict Detection first.")
        st.button(
            "← Back to Conflict Detection",
            on_click=navigate_to,
            args=("Conflict Detection",),
            width="stretch",
        )
        return

    decision: DecisionResult | None = st.session_state.get("decision_result")
    if decision is None:
        prev_status = case_summary.decision_status
        decision = evaluate_permit_decision(
            analysis,
            evidence_items,
            docs_count=len(documents),
        )
        apply_decision_result(decision, case_summary)
        if case_summary.decision_status != prev_status:
            st.rerun()

    hero_cls = {
        "APPROVE": "nirnay-hero-approve",
        "NEEDS REVIEW": "nirnay-hero-review",
    }.get(decision.outcome, "nirnay-hero-insufficient")

    st.markdown(
        f"""
        <div class="{hero_cls}">
            <div style="font-size:1.35rem; font-weight:700; color:#0F172A;">
                {html.escape(decision.outcome)}
            </div>
            <div style="font-size:0.98rem; color:#334155; margin-top:0.35rem;">
                {html.escape(decision.explanation)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown(build_reliability_gauge_svg(decision.reliability_pct), unsafe_allow_html=True)
        st.caption(decision.reliability_label)
        if decision.uncertainty_notes:
            for note in decision.uncertainty_notes:
                st.markdown(f"- {note}")
        else:
            st.markdown("- No completeness or consistency deductions detected.")

    if st.button("Save Audit Snapshot", type="primary", width="stretch"):
        try:
            record = build_audit_record(
                case_summary=case_summary,
                documents=documents,
                evidence_items=evidence_items,
                analysis=analysis,
                decision=decision,
            )
            saved_id = save_audit_record(record, db_path=DEFAULT_DB_PATH)
            st.session_state["last_audit_id"] = saved_id
        except ValueError as exc:
            st.error(str(exc))

    last_audit_id = st.session_state.get("last_audit_id")
    if last_audit_id:
        st.success(f"Saved immutable audit snapshot: `{last_audit_id}`")

    preview_record = build_audit_record(
        case_summary=case_summary,
        documents=documents,
        evidence_items=evidence_items,
        analysis=analysis,
        decision=decision,
        audit_id=last_audit_id or f"{case_summary.case_id}-PREVIEW",
    )
    pdf_bytes = generate_audit_pdf(preview_record)
    st.download_button(
        label="Download Complete Report (PDF)",
        data=pdf_bytes,
        file_name=f"{preview_record['audit_id']}_report.pdf",
        mime="application/pdf",
        width="stretch",
    )

    st.button(
        "View Evidence Graph →",
        key="decision_to_graph",
        on_click=navigate_to,
        args=("Evidence Relationship Graph",),
        width="stretch",
    )

    with st.expander("Deterministic Rule Trace"):
        rule_rows = [
            {
                "Rule ID": check.rule_id,
                "Rule": check.rule_name,
                "Result": "PASS" if check.passed else "FAIL",
                "Explanation": check.detail,
            }
            for check in decision.rule_checks
        ]
        st.dataframe(pd.DataFrame(rule_rows), width="stretch", hide_index=True)

    with st.expander("Supporting Evidence Considered"):
        if evidence_items:
            st.dataframe(
                pd.DataFrame(evidence_as_records(evidence_items)),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No supporting evidence items recorded.")
