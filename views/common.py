"""Shared UI helpers used across Nirnay view modules."""

import streamlit as st

from src.models import CaseSummary


def render_planned_stage(
    title: str,
    milestone_label: str,
    summary: str,
    planned_items: list[str],
    case_summary: CaseSummary,
    note: str | None = None,
) -> None:
    """Render a consistent preview screen for stages scheduled in upcoming milestones."""
    st.header(title)
    st.caption(
        f"Active Case: {case_summary.case_id} | Scenario: {case_summary.scenario_name}"
    )

    st.info(f"**{milestone_label}** — {summary}")

    if note:
        st.markdown(f"> {note}")

    st.subheader("What this screen will handle")
    for item in planned_items:
        st.markdown(f"- {item}")
