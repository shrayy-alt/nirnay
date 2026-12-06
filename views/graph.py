"""Evidence Relationship Graph view for Nirnay."""

import streamlit as st

from src.graph_builder import build_evidence_graph, build_plotly_graph_figure
from src.models import (
    AnalysisResult,
    CaseSummary,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
)
from views.common import navigate_to


def render(case_summary: CaseSummary) -> None:
    """Render the interactive NetworkX + Plotly Evidence Relationship Graph."""
    st.header("Evidence Relationship Graph")
    st.caption(f"Case {case_summary.case_id} — How documents, facts, conflicts, and rules connect.")

    documents: list[ExtractedDocument] = st.session_state.get("documents", [])
    evidence_items: list[EvidenceItem] = st.session_state.get("evidence_items", [])
    analysis: AnalysisResult | None = st.session_state.get("analysis_result")
    decision: DecisionResult | None = st.session_state.get("decision_result")

    if not evidence_items:
        st.info("No extracted evidence yet. Run Evidence Analysis first to build the graph.")
        st.button(
            "← Back to Evidence Analysis",
            on_click=navigate_to,
            args=("Evidence Analysis",),
            width="stretch",
        )
        return

    graph = build_evidence_graph(
        documents,
        evidence_items,
        analysis=analysis,
        decision=decision,
    )
    unresolved = sum(1 for c in (analysis.conflicts if analysis else []) if not c.resolved)
    resolved = sum(1 for c in (analysis.conflicts if analysis else []) if c.resolved)

    with st.container(border=True):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Nodes", graph.number_of_nodes())
        m2.metric("Edges", graph.number_of_edges())
        m3.metric("Unresolved", unresolved)
        m4.metric("Resolved", resolved)

        fig = build_plotly_graph_figure(graph)
        st.plotly_chart(fig, width="content", config={"displayModeBar": False})

    st.button(
        "Continue to Audit History →",
        key="graph_to_history",
        type="primary",
        on_click=navigate_to,
        args=("Audit History",),
        width="stretch",
    )
