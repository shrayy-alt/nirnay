# Nirnay — Milestone 7: Evidence Relationship Graph Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an interactive **Evidence Relationship Graph** using `NetworkX` and `Plotly` that links Documents → Evidence Items → Permit Fields → Conflicts (resolved vs. unresolved) → Decision, and wire it into `views/graph.py`.

**Architecture:** `src/graph_builder.py` constructs a typed `networkx.DiGraph` from the active case's documents, evidence items, optional `AnalysisResult`, and optional `DecisionResult`, then converts it into a `plotly.graph_objects.Figure` with deterministic layout (`seed=42`), color-coded node groups, and hover provenance details. `views/graph.py` renders the interactive chart, node/edge summary metrics, and legend.

**Architecture Diagram:**

```mermaid
graph LR
    DOC["Document Nodes"] --> EV["Evidence Nodes"]
    EV --> FLD["Permit Field Nodes"]
    EV --> CONF["Conflict Nodes (Resolved / Unresolved)"]
    FLD --> DEC["Decision Node"]
    CONF --> DEC
```

**Tech Stack:** Python `3.13.7`, Streamlit `1.67.0`, `networkx` (`3.7`), `plotly`, Python stdlib (`unittest`).

**Spec:** [2026-12-03-nirnay-design.md](file:///d:/SpectoV/docs/superpowers/specs/2026-12-03-nirnay-design.md) (Sections 6 & 7 Milestone 7)

## Global Constraints

- Keep UI title **Nirnay** and fictional **Community Workshop Permit** domain.
- Visually distinguish **unresolved** vs. **resolved** conflict nodes.
- Update `requirements.txt` with `plotly` and `networkx` as active dependencies.
- Keep all Milestones 1–6 tests passing alongside Milestone 7 tests (`python -m unittest discover -s tests -v`).

## Review Focus

1. **Empty / partial pipeline states:** Graph builder and `views/graph.py` must work cleanly whether only `evidence_items` exist, `analysis` exists without `decision`, or the full pipeline ran. Covered in Tasks 2 & 3.
2. **Resolved vs. unresolved conflict distinction:** Unresolved conflicts must be tagged `conflict_unresolved` and resolved conflicts tagged `conflict_resolved` with distinct colors/labels. Covered in Task 2.
3. **Single-node / trivial graph layout:** `nx.spring_layout` on 1-node or disconnected graphs must not raise errors when building Plotly traces. Covered in Task 2.

---

### Task 1: Dependencies (`plotly` & `networkx`) in `requirements.txt`

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Verify `plotly` and `networkx` are installed and uncomment them in `requirements.txt`**

Run `python -c "import networkx, plotly"` and update `requirements.txt`.

- [ ] **Step 2: Commit**

```bash
git add requirements.txt
git commit -m "chore: activate plotly and networkx in requirements.txt"
```

---

### Task 2: NetworkX & Plotly Graph Builder (`src/graph_builder.py`)

**Files:**
- Create: `src/graph_builder.py`
- Create: `tests/test_graph_builder.py`

**Interfaces:**
- Consumes: `AnalysisResult`, `DecisionResult`, `EvidenceItem`, `ExtractedDocument` from `src/models.py`
- Produces (in `src/graph_builder.py`):
  - `build_evidence_graph(documents: list[ExtractedDocument], evidence_items: list[EvidenceItem], analysis: AnalysisResult | None = None, decision: DecisionResult | None = None) -> nx.DiGraph`
  - `build_plotly_graph_figure(graph: nx.DiGraph) -> go.Figure`

- [ ] **Step 1: Write failing tests in `tests/test_graph_builder.py`**

Tests:
- `clean_permit` full pipeline → graph contains document, evidence, field, and decision nodes with expected edges, and `build_plotly_graph_figure(graph)` returns a `plotly.graph_objects.Figure` with non-empty traces
- `conflict_permit` unresolved vs. resolved → conflict node `node_type` switches from `"conflict_unresolved"` to `"conflict_resolved"`
- Empty evidence list → returns empty `DiGraph` (`0` nodes) and valid `Figure` without crashing

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_graph_builder.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.graph_builder'`.

- [ ] **Step 3: Implement `src/graph_builder.py`**

Implement `build_evidence_graph` and `build_plotly_graph_figure`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_graph_builder.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/graph_builder.py tests/test_graph_builder.py
git commit -m "feat: add NetworkX and Plotly evidence relationship graph builder"
```

---

### Task 3: Wire `views/graph.py` and End-to-End `AppTest`

**Files:**
- Modify: `views/graph.py`
- Modify: `tests/test_views.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `build_evidence_graph`, `build_plotly_graph_figure` from `src/graph_builder.py`
- Produces: live `views/graph.py` rendering interactive Plotly chart + metrics

- [ ] **Step 1: Write failing tests in `tests/test_views.py` and `tests/test_app.py`**

- Update `tests/test_views.py`: exclude `"graph"` from `test_stage_views_use_friendly_coming_next_copy`.
- Add `AppTest` in `tests/test_app.py` navigating through `conflict_permit` to `Evidence Relationship Graph` and asserting zero exceptions and rendered chart/metrics.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_views.py tests/test_app.py -v`
Expected: FAIL on `test_stage_views_use_friendly_coming_next_copy` (`"graph"` is still placeholder).

- [ ] **Step 3: Implement `views/graph.py`**

Implement empty state + `st.plotly_chart(fig, width="stretch")` + node/edge metrics.

- [ ] **Step 4: Run full test suite and live Streamlit check**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (all tests pass).
Verify live `streamlit run app.py --server.headless true --server.port 8599` returns `HTTP 200: ok`.

- [ ] **Step 5: Commit**

```bash
git add views/graph.py tests/test_views.py tests/test_app.py
git commit -m "feat: wire interactive Evidence Relationship Graph view"
```
