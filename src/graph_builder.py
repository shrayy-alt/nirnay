"""NetworkX and Plotly evidence relationship graph builder for Nirnay."""

import networkx as nx
import plotly.graph_objects as go

from src.models import (
    AnalysisResult,
    DecisionResult,
    EvidenceItem,
    ExtractedDocument,
)

NODE_STYLES: dict[str, tuple[str, str, int]] = {
    "document": ("Document", "#64748B", 0),
    "evidence": ("Evidence", "#3B82F6", 1),
    "field": ("Permit Field", "#8B5CF6", 2),
    "conflict_unresolved": ("Unresolved Conflict", "#EF4444", 3),
    "conflict_resolved": ("Resolved Conflict", "#F59E0B", 3),
    "decision": ("Decision", "#10B981", 4),
}


def build_evidence_graph(
    documents: list[ExtractedDocument],
    evidence_items: list[EvidenceItem],
    analysis: AnalysisResult | None = None,
    decision: DecisionResult | None = None,
) -> nx.DiGraph:
    """Build a directed graph linking Documents -> Evidence -> Fields -> Conflicts -> Decision."""
    graph = nx.DiGraph()

    for doc in documents:
        graph.add_node(
            f"doc:{doc.filename}",
            label=doc.filename,
            node_type="document",
            hover=f"Document: {doc.filename} ({len(doc.pages)} page(s))",
        )

    field_nodes: set[str] = set()
    for item in evidence_items:
        doc_node = f"doc:{item.source_document}"
        if doc_node not in graph:
            graph.add_node(
                doc_node,
                label=item.source_document,
                node_type="document",
                hover=f"Document: {item.source_document}",
            )

        ev_node = f"ev:{item.evidence_id}"
        graph.add_node(
            ev_node,
            label=item.evidence_id,
            node_type="evidence",
            hover=f"{item.evidence_id}: {item.field}={item.value} ({item.source_reference})",
        )
        graph.add_edge(doc_node, ev_node)

        field_node = f"field:{item.field}"
        if field_node not in graph:
            graph.add_node(
                field_node,
                label=item.field,
                node_type="field",
                hover=f"Permit Field: {item.field}",
            )
            field_nodes.add(field_node)
        graph.add_edge(ev_node, field_node)

    conflict_nodes: list[str] = []
    if analysis is not None:
        for conflict in analysis.conflicts:
            conf_node = f"conf:{conflict.conflict_id}"
            conf_type = "conflict_resolved" if conflict.resolved else "conflict_unresolved"
            status_text = (
                f"Resolved ({conflict.chosen_evidence_id}): {conflict.resolution_note}"
                if conflict.resolved
                else "Unresolved contradiction"
            )
            graph.add_node(
                conf_node,
                label=conflict.conflict_id,
                node_type=conf_type,
                hover=f"{conflict.conflict_id} ({conflict.field}): {status_text}",
            )
            conflict_nodes.append(conf_node)
            for item in conflict.items:
                ev_node = f"ev:{item.evidence_id}"
                if ev_node in graph:
                    graph.add_edge(ev_node, conf_node)

    if decision is not None:
        dec_node = f"decision:{decision.outcome}"
        graph.add_node(
            dec_node,
            label=decision.outcome,
            node_type="decision",
            hover=f"Decision: {decision.outcome} ({decision.reliability_pct}%)",
        )
        for field_node in sorted(field_nodes):
            graph.add_edge(field_node, dec_node)
        for conf_node in conflict_nodes:
            graph.add_edge(conf_node, dec_node)

    return graph


def _layered_positions(graph: nx.DiGraph) -> dict[str, tuple[float, float]]:
    """Compute clean, non-overlapping left-to-right column positions by node type."""
    columns: dict[int, list[str]] = {}
    for node_id, data in graph.nodes(data=True):
        _, _, col_idx = NODE_STYLES.get(data.get("node_type", "evidence"), ("Node", "#94A3B8", 1))
        columns.setdefault(col_idx, []).append(node_id)

    positions: dict[str, tuple[float, float]] = {}
    for col_idx, nodes in columns.items():
        count = len(nodes)
        for row_idx, node_id in enumerate(nodes):
            y_pos = 0.0 if count == 1 else (count - 1) / 2.0 - row_idx
            positions[node_id] = (float(col_idx), y_pos)
    return positions


def build_plotly_graph_figure(graph: nx.DiGraph) -> go.Figure:
    """Render an Evidence Relationship DiGraph as an interactive Plotly figure."""
    fig = go.Figure()
    if graph.number_of_nodes() == 0:
        fig.update_layout(
            title="No evidence graph available yet",
            xaxis={"visible": False},
            yaxis={"visible": False},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        return fig

    pos = _layered_positions(graph)

    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for src, dst in graph.edges():
        x0, y0 = pos[src]
        x1, y1 = pos[dst]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    fig.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line={"width": 1.2, "color": "rgba(148, 163, 184, 0.55)"},
            hoverinfo="none",
            showlegend=False,
        )
    )

    for node_type, (legend_name, color, _) in NODE_STYLES.items():
        matching = [
            (nid, data)
            for nid, data in graph.nodes(data=True)
            if data.get("node_type") == node_type
        ]
        if not matching:
            continue
        fig.add_trace(
            go.Scatter(
                x=[pos[nid][0] for nid, _ in matching],
                y=[pos[nid][1] for nid, _ in matching],
                mode="markers+text",
                name=legend_name,
                text=[data.get("label", nid) for nid, data in matching],
                textposition="top center",
                textfont={"size": 11, "color": "#0F172A"},
                hovertext=[data.get("hover", nid) for nid, data in matching],
                hoverinfo="text",
                marker={"size": 16, "color": color, "line": {"width": 1.5, "color": "#FFFFFF"}},
            )
        )

    all_y = [coords[1] for coords in pos.values()]
    min_y = min(all_y) if all_y else -1.0
    max_y = max(all_y) if all_y else 1.0

    fig.update_layout(
        title={
            "text": "Evidence Relationship Graph",
            "y": 0.96,
            "x": 0.02,
            "xanchor": "left",
        },
        height=540,
        width=620,
        autosize=False,
        margin={"l": 20, "r": 20, "t": 75, "b": 70},
        xaxis={"visible": False, "range": [-1.1, 5.1]},
        yaxis={"visible": False, "range": [min_y - 1.25, max_y + 1.0]},
        legend={"orientation": "h", "yanchor": "top", "y": -0.05, "x": 0.0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig
