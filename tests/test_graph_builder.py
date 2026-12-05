import unittest

import plotly.graph_objects as go

from src.ai_extractor import extract_evidence_from_documents
from src.analyzer import analyze_evidence, compute_effective_values, resolve_conflict
from src.decision_engine import evaluate_permit_decision
from src.extractor import load_sample_case
from src.graph_builder import build_evidence_graph, build_plotly_graph_figure


class TestGraphBuilder(unittest.TestCase):
    def test_clean_permit_graph_has_documents_evidence_fields_and_decision(self) -> None:
        docs = load_sample_case("clean_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)
        decision = evaluate_permit_decision(analysis, items, docs_count=len(docs))

        graph = build_evidence_graph(docs, items, analysis=analysis, decision=decision)
        node_types = {data["node_type"] for _, data in graph.nodes(data=True)}
        self.assertEqual(node_types, {"document", "evidence", "field", "decision"})
        self.assertGreater(graph.number_of_edges(), 0)

        fig = build_plotly_graph_figure(graph)
        self.assertIsInstance(fig, go.Figure)
        self.assertGreater(len(fig.data), 0)

    def test_conflict_nodes_distinguish_unresolved_and_resolved(self) -> None:
        docs = load_sample_case("conflict_permit")
        items, _ = extract_evidence_from_documents(docs, api_key="")
        analysis = analyze_evidence(items)

        unresolved_graph = build_evidence_graph(docs, items, analysis=analysis)
        self.assertEqual(
            unresolved_graph.nodes["conf:CONF-1"]["node_type"],
            "conflict_unresolved",
        )

        analysis.conflicts[0] = resolve_conflict(
            analysis.conflicts[0],
            analysis.conflicts[0].items[1].evidence_id,
            "Venue letter authoritative.",
        )
        analysis.effective_values = compute_effective_values(items, analysis.conflicts)

        resolved_graph = build_evidence_graph(docs, items, analysis=analysis)
        self.assertEqual(
            resolved_graph.nodes["conf:CONF-1"]["node_type"],
            "conflict_resolved",
        )

    def test_empty_graph_builds_valid_plotly_figure(self) -> None:
        graph = build_evidence_graph([], [])
        self.assertEqual(graph.number_of_nodes(), 0)
        fig = build_plotly_graph_figure(graph)
        self.assertIsInstance(fig, go.Figure)


if __name__ == "__main__":
    unittest.main()
