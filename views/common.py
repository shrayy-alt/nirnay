"""Shared UI helpers and minimal top progress bar for Nirnay."""

import html

import streamlit as st

from src.models import CaseSummary, NAV_SECTIONS, get_step_position


def navigate_to(page_key: str) -> None:
    """Safely update active navigation section inside a Streamlit button callback."""
    if page_key in NAV_SECTIONS:
        st.session_state["nav_section"] = page_key


def render_step_progress(current_page: str) -> None:
    """Render minimal top wizard bar on workflow steps (omitted on Overview)."""
    if current_page == NAV_SECTIONS[0]:
        return
    step_num, total = get_step_position(current_page)
    idx = step_num - 1
    prev_target = NAV_SECTIONS[idx - 1] if idx > 0 else NAV_SECTIONS[0]

    back_col, bar_col, count_col = st.columns([1, 6, 1.4], vertical_alignment="center")
    back_col.button(
        "←",
        key=f"top_back_{idx}",
        disabled=(idx == 0),
        on_click=navigate_to,
        args=(prev_target,),
        help="Go back to previous step",
    )
    bar_col.progress(step_num / total)
    count_col.markdown(
        f'<div class="nirnay-step-counter">{step_num} of {total}</div>',
        unsafe_allow_html=True,
    )


def render_planned_stage(
    title: str,
    milestone_label: str,
    summary: str,
    planned_items: list[str],
    case_summary: CaseSummary,
    note: str | None = None,
) -> None:
    """Render a clean fallback card for any unimplemented view."""
    st.header(title)
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )
    st.info(f"**{html.escape(milestone_label)}** — {html.escape(summary)}")
    if note:
        st.markdown(f"> {note}")
    for item in planned_items:
        st.markdown(f"- {item}")
