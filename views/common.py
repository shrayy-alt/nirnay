"""Shared UI helpers, progress bar, and step navigation for Nirnay."""

import html

import streamlit as st

from src.models import CaseSummary, NAV_SECTIONS, get_step_position

# Short pill labels so the 8-step horizontal progress indicator fits cleanly.
STEP_SHORT_LABELS: tuple[str, ...] = (
    "1. Home",
    "2. Upload",
    "3. Evidence",
    "4. Conflicts",
    "5. Decision",
    "6. Graph",
    "7. History",
    "8. Feedback",
)


def navigate_to(page_key: str) -> None:
    """Safely update active navigation section inside a Streamlit button callback."""
    if page_key in NAV_SECTIONS:
        st.session_state["nav_section"] = page_key


def render_step_progress(current_page: str) -> None:
    """Render the top walkthrough progress bar and 8-step indicator across screens."""
    step_num, total = get_step_position(current_page)
    safe_page = html.escape(current_page if current_page in NAV_SECTIONS else NAV_SECTIONS[0])
    st.progress(
        step_num / total,
        text=f"Walkthrough Progress — Step {step_num} of {total}: {safe_page}",
    )

    cols = st.columns(total)
    for idx, (col, label) in enumerate(zip(cols, STEP_SHORT_LABELS), start=1):
        safe_label = html.escape(label)
        if idx < step_num:
            css_class = "nirnay-step-pill nirnay-step-done"
            text = f"✓ {safe_label}"
        elif idx == step_num:
            css_class = "nirnay-step-pill nirnay-step-active"
            text = safe_label
        else:
            css_class = "nirnay-step-pill"
            text = safe_label
        col.markdown(
            f'<div class="{css_class}">{text}</div>',
            unsafe_allow_html=True,
        )


def render_step_navigation(current_page: str) -> None:
    """Render Previous Step and Next Step buttons at the bottom of each screen."""
    step_num, total = get_step_position(current_page)
    idx = step_num - 1

    st.markdown("---")
    prev_col, _, next_col = st.columns([1, 2, 1])

    prev_target = NAV_SECTIONS[idx - 1] if idx > 0 else NAV_SECTIONS[0]
    next_target = NAV_SECTIONS[idx + 1] if idx < total - 1 else NAV_SECTIONS[-1]

    prev_col.button(
        "← Previous Step",
        key=f"prev_step_{idx}",
        disabled=(idx == 0),
        on_click=navigate_to,
        args=(prev_target,),
        width="stretch",
    )
    next_col.button(
        "Next Step →",
        key=f"next_step_{idx}",
        type="primary",
        disabled=(idx == total - 1),
        on_click=navigate_to,
        args=(next_target,),
        width="stretch",
    )


def render_planned_stage(
    title: str,
    milestone_label: str,
    summary: str,
    planned_items: list[str],
    case_summary: CaseSummary,
    note: str | None = None,
) -> None:
    """Render a clear, beginner-friendly screen for stages arriving in upcoming steps."""
    st.header(title)
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    st.info(f"**{milestone_label}** — {summary}")

    if note:
        st.markdown(f"> {note}")

    st.subheader("What this step will do")
    for item in planned_items:
        st.markdown(f"- {item}")
