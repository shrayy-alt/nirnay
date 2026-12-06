"""Overview Dashboard view for Nirnay."""

import html

import pandas as pd
import streamlit as st

from src.models import (
    CaseSummary,
    completed_pipeline_steps,
    schema_as_records,
)
from views.common import navigate_to

PROJECT_PROGRESS_STAGES: tuple[str, ...] = (
    "Document Upload",
    "Evidence Extraction",
    "Validation",
    "Conflict Check",
    "Decision Engine",
    "Confidence Analysis",
    "Report Generation",
    "Feedback",
    "Complete",
)

HERO_ILLUSTRATION_SVG = """
<svg viewBox="0 0 260 150" width="100%" style="max-width:250px;" fill="none" xmlns="http://www.w3.org/2000/svg">
  <ellipse cx="145" cy="82" rx="98" ry="62" fill="#F3F0FF"/>
  <circle cx="42" cy="54" r="3" fill="#C4B5FD"/>
  <circle cx="58" cy="116" r="2.5" fill="#DDD6FE"/>
  <rect x="86" y="18" width="96" height="114" rx="12" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="1.5"/>
  <path d="M164 18L182 36H168C165.8 36 164 34.2 164 32V18Z" fill="#EDE9FE"/>
  <rect x="102" y="38" width="52" height="7" rx="3.5" fill="#DDD6FE"/>
  <rect x="102" y="54" width="64" height="6" rx="3" fill="#E5E7EB"/>
  <rect x="102" y="68" width="58" height="6" rx="3" fill="#E5E7EB"/>
  <rect x="102" y="82" width="46" height="6" rx="3" fill="#E5E7EB"/>
  <rect x="102" y="96" width="36" height="6" rx="3" fill="#E5E7EB"/>
  <circle cx="176" cy="100" r="21" fill="#FFFFFF" stroke="#5B21B6" stroke-width="4.5"/>
  <circle cx="176" cy="100" r="14" fill="#EDE9FE" opacity="0.55"/>
  <path d="M192 115L206 129" stroke="#5B21B6" stroke-width="5.5" stroke-linecap="round"/>
  <path d="M222 44C222 44 236 49 236 62C236 74 222 81 222 81C222 81 208 74 208 62C208 49 222 44 222 44Z" fill="#8B5CF6"/>
  <path d="M216.5 62.5L220.2 66.2L227.8 58.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

QUICK_ACTIONS: tuple[dict[str, str], ...] = (
    {
        "key": "qa_upload",
        "target": "Document Upload",
        "title": "Upload Documents",
        "desc": "Add your evidence files",
        "bg": "#F3F0FF",
        "border": "#E9D5FF",
        "accent": "#6D28D9",
        "icon": (
            '<svg width="26" height="26" viewBox="0 0 24 24" fill="none">'
            '<path d="M7 18C4.8 18 3 16.2 3 14C3 12 4.5 10.3 6.4 10C7.1 6.6 10.1 4 13.7 4'
            'C17.8 4 21 7.2 21 11.2C21 14.9 18.2 17.9 14.6 18" stroke="#6D28D9" stroke-width="1.9" stroke-linecap="round"/>'
            '<path d="M12 19V11M12 11L9 14M12 11L15 14" stroke="#6D28D9" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
            "</svg>"
        ),
    },
    {
        "key": "qa_evidence",
        "target": "Evidence Analysis",
        "title": "Analyze Evidence",
        "desc": "Let AI examine the data",
        "bg": "#EFF6FF",
        "border": "#DBEAFE",
        "accent": "#2563EB",
        "icon": (
            '<svg width="26" height="26" viewBox="0 0 24 24" fill="none">'
            '<circle cx="11" cy="11" r="6.5" stroke="#2563EB" stroke-width="1.9"/>'
            '<path d="M16 16L20 20" stroke="#2563EB" stroke-width="1.9" stroke-linecap="round"/>'
            "</svg>"
        ),
    },
    {
        "key": "qa_conflicts",
        "target": "Conflict Detection",
        "title": "Detect Conflicts",
        "desc": "Find contradictions",
        "bg": "#ECFDF5",
        "border": "#D1FAE5",
        "accent": "#059669",
        "icon": (
            '<svg width="26" height="26" viewBox="0 0 24 24" fill="none">'
            '<path d="M12 3L19 6V11.5C19 16 16 19.6 12 21C8 19.6 5 16 5 11.5V6L12 3Z" '
            'stroke="#059669" stroke-width="1.9" stroke-linejoin="round"/>'
            '<path d="M12 8.5V12.5M12 15.5H12.01" stroke="#059669" stroke-width="2" stroke-linecap="round"/>'
            "</svg>"
        ),
    },
    {
        "key": "qa_decision",
        "target": "Decision Report",
        "title": "Get Decision",
        "desc": "View transparent results",
        "bg": "#FFF7ED",
        "border": "#FFEDD5",
        "accent": "#EA580C",
        "icon": (
            '<svg width="26" height="26" viewBox="0 0 24 24" fill="none">'
            '<rect x="5" y="3.5" width="14" height="17" rx="2.5" stroke="#EA580C" stroke-width="1.9"/>'
            '<path d="M8.5 8.5H15.5M8.5 12H15.5M8.5 15.5H13" stroke="#EA580C" stroke-width="1.8" stroke-linecap="round"/>'
            "</svg>"
        ),
    },
)

LIGHTBULB_SVG = """
<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M9 18H15M10 21H14M12 3C8.7 3 6 5.7 6 9C6 11.2 7.2 13.1 9 14.2V15.5C9 16.1 9.4 16.5 10 16.5H14C14.6 16.5 15 16.1 15 15.5V14.2C16.8 13.1 18 11.2 18 9C18 5.7 15.3 3 12 3Z"
        stroke="#6D28D9" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def _effective_completed_stages(case_summary: CaseSummary) -> int:
    """Compute completed stages including saved audit snapshot completion."""
    completed = completed_pipeline_steps(case_summary)
    if st.session_state.get("last_audit_id") and completed >= 8:
        return 9
    return completed


def _render_project_progress(completed_count: int) -> str:
    """Build horizontal 9-stage progress stepper HTML matching the SaaS reference."""
    nodes_html: list[str] = []
    total = len(PROJECT_PROGRESS_STAGES)
    for idx, label in enumerate(PROJECT_PROGRESS_STAGES):
        is_done = idx < completed_count
        circle_bg = "#6D28D9" if is_done else "#F1F5F9"
        circle_border = "#6D28D9" if is_done else "#E2E8F0"
        check_color = "#FFFFFF" if is_done else "#CBD5E1"
        text_color = "#1E1B4B" if is_done else "#64748B"
        text_weight = "600" if is_done else "500"
        line_right = ""
        if idx < total - 1:
            line_color = "#6D28D9" if (idx + 1) < completed_count else "#E2E8F0"
            line_right = (
                f'<div style="position:absolute; top:13px; left:50%; width:100%; '
                f'height:2px; background:{line_color}; z-index:0;"></div>'
            )

        nodes_html.append(
            f'<div style="position:relative; flex:1; text-align:center; min-width:0;">'
            f"{line_right}"
            f'<div style="position:relative; z-index:1; width:26px; height:26px; margin:0 auto 0.4rem auto; '
            f'border-radius:999px; background:{circle_bg}; border:1.5px solid {circle_border}; '
            f'display:flex; align-items:center; justify-content:center;">'
            f'<svg width="12" height="12" viewBox="0 0 16 16" fill="none">'
            f'<path d="M3.5 8.5L6.5 11.5L12.5 4.5" stroke="{check_color}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>'
            f"</div>"
            f'<div style="font-size:0.68rem; line-height:1.2; color:{text_color}; font-weight:{text_weight}; '
            f'word-break:break-word;">'
            f"{html.escape(label)}</div>"
            f"</div>"
        )

    return (
        '<div class="nirnay-card" style="margin-top:0.5rem;">'
        '<div style="display:flex; align-items:center; gap:0.5rem; margin-bottom:1rem;">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none">'
        '<path d="M4 20V14M10 20V8M16 20V11M22 20V4" stroke="#6D28D9" stroke-width="2.2" stroke-linecap="round"/></svg>'
        '<span style="font-weight:700; font-size:0.98rem;">Project Progress</span>'
        "</div>"
        '<div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.25rem; overflow-x:auto; padding-bottom:0.25rem;">'
        + "".join(nodes_html)
        + "</div></div>"
    )


def render(case_summary: CaseSummary) -> None:
    """Render the Nirnay Overview dashboard matching the SaaS reference layout."""
    hero_left, hero_right = st.columns([1.6, 1], vertical_alignment="center")
    with hero_left:
        st.markdown(
            """
            <div style="padding:0.25rem 0 0.75rem 0;">
                <h1 style="margin:0; font-size:2.35rem; font-weight:800; letter-spacing:-0.02em; line-height:1.15;">
                    Welcome to <span style="color:#6D28D9;">Nirnay</span>
                </h1>
                <p class="nirnay-muted" style="margin:0.55rem 0 0 0; font-size:1.05rem;">
                    AI-powered evidence verification and decision auditing
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with hero_right:
        st.markdown(
            f'<div style="display:flex; justify-content:flex-end;">{HERO_ILLUSTRATION_SVG}</div>',
            unsafe_allow_html=True,
        )

    cols = st.columns(4)
    for col, card in zip(cols, QUICK_ACTIONS):
        with col:
            card_html = (
                f'<div style="background:{card["bg"]}; border:1px solid {card["border"]}; border-radius:16px;'
                f' padding:1rem 1rem 0.85rem 1rem; min-height:124px; margin-bottom:0.4rem;">'
                f'<div style="margin-bottom:0.65rem;">{card["icon"]}</div>'
                f'<div style="font-weight:700; font-size:0.98rem; color:#1E1B4B; margin-bottom:0.2rem;">'
                f'{html.escape(card["title"])}</div>'
                f'<div style="font-size:0.83rem; color:#475569; line-height:1.3;">'
                f'{html.escape(card["desc"])}</div>'
                f"</div>"
            )
            st.markdown(card_html, unsafe_allow_html=True)
            st.button(
                "Open →",
                key=card["key"],
                on_click=navigate_to,
                args=(card["target"],),
                width="stretch",
            )

    completed_count = _effective_completed_stages(case_summary)
    st.markdown(_render_project_progress(completed_count), unsafe_allow_html=True)

    banner_html = (
        '<div style="background:linear-gradient(90deg, #F3F0FF 0%, #EDE9FE 100%);'
        ' border:1px solid #DDD6FE; border-radius:14px;'
        ' padding:0.9rem 1.25rem; display:flex; align-items:center; gap:0.75rem; margin-top:0.25rem;">'
        f"{LIGHTBULB_SVG}"
        '<span style="color:#5B21B6; font-style:italic; font-weight:500; font-size:0.96rem;">'
        "Transparent AI. Trustworthy Decisions."
        "</span></div>"
    )
    st.markdown(banner_html, unsafe_allow_html=True)

    with st.expander("View Audited Permit Schema"):
        st.caption(
            f"Active Case: {case_summary.case_id} — {case_summary.scenario_name}"
        )
        st.dataframe(pd.DataFrame(schema_as_records()), width="stretch", hide_index=True)
