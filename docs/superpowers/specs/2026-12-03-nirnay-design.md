# Nirnay — Design Document

**Project:** Nirnay (SpectoV National Hackathon 2026 — TrustChain AI Problem Statement)  
**Domain:** Fictional, low-stakes **Community Workshop Permit** verification & decision auditing  
**Date:** 2026-12-03  

---

## 1. Intent & Why

Most AI tools emit an answer without showing what evidence they read, where each fact came from, whether sources disagreed, what was missing, or whether the decision turned out right later.

**Nirnay** is an AI-assisted **evidence verification and decision auditing dashboard** that separates *evidence extraction* (done by Claude API with strict source provenance) from *decision making* (done by transparent, deterministic Python rules). Every decision is explainable, traceable down to document + page references, logged as a structured JSON audit record in SQLite, and paired with post-decision outcome feedback.

**Audience & Constraints:**
- Built for a **Python beginner**: every module must be small, readable, well-commented, and tested before moving to the next milestone.
- Built **step by step** rather than all at once. Milestone 1 delivers the organized repository and basic 8-page Streamlit dashboard first, without premature AI wiring.
- Strictly uses **fictional, low-stakes Community Workshop Permit scenarios** (no real financial, medical, legal, or employment decisions).

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
- Single entry command: `streamlit run app.py` with UI title **Nirnay**.
- Clean, modern, neutral light/dark-compatible dashboard across all **8 required views**:
  1. Home Dashboard
  2. Document Upload
  3. Evidence Analysis
  4. Conflict Detection
  5. Decision Report
  6. Evidence Relationship Graph
  7. Audit History
  8. Outcome Feedback
- Provenance-preserving extraction (`source_document`, `page_number`, `extracted_statement`, `field`, `value`, `evidence_id`).
- Cross-document conflict detection and required-field missing-evidence detection.
- Rule-based decision engine returning `APPROVE`, `NEEDS REVIEW`, or `INSUFFICIENT EVIDENCE` with explicit rule traces.
- Honest **Evidence Reliability Indicator (%)** derived from transparent factors (source completeness, missing fields, contradictions) and explicitly labeled as a heuristic indicator—never presented as a calibrated statistical probability.
- Structured JSON audit trail persisted in SQLite (`audit_logs` and `outcome_feedback`).
- Interactive Evidence Relationship Graph (NetworkX + Plotly).
- GitHub-ready repository with `requirements.txt`, `.gitignore`, tests, and beginner-friendly documentation.

### Non-Goals
- Multi-user authentication, cloud deployment pipelines, or microservices (no FastAPI/React split).
- Real-world regulatory, legal, medical, or financial decision-making.
- Implementing all AI, graph, and database features in Milestone 1.

### Anti-Goals
- Letting an LLM decide `APPROVE` / `NEEDS REVIEW` directly without deterministic Python rules.
- Presenting a heuristic score as a true probability.
- Putting all 8 pages and backend logic into one monolithic `app.py`.

---

## 3. Technical Constraints & Environment

- **OS / Runtime:** Windows, Python `3.13.7`.
- **Pre-installed packages:** `streamlit` (`1.67.0`), `pandas` (`3.1.2`), `requests` (`2.34.2`), plus Python stdlib (`sqlite3`, `json`, `dataclasses`, `unittest`).
- **Additional packages (installed incrementally as needed):** `pymupdf`, `anthropic`, `plotly`, `networkx`, `python-dotenv`, `pytest`.
- **Workspace state at start:** Empty folder (`d:\SpectoV`) containing only `.agents\`. No prior `app.py`, `requirements.txt`, or `.git` repository existed.

---

## 4. Architecture Approaches Considered

1. **Approach 1 (Selected): Modular Single-Entry App (`app.py` + `views/` + `src/`)**
   - `app.py` handles page setup, neutral styling, sidebar navigation across all 8 sections, and an active permit case summary in `st.session_state`.
   - `views/` holds 8 small UI modules (one per screen).
   - `src/` holds pure-Python logic modules (extraction, AI parsing, conflict analysis, rules, audit/SQLite, graph), independently testable without running Streamlit.
   - **Why selected:** Keeps `app.py` clean and readable for a beginner, supports step-by-step milestone testing, and maintains a cohesive hackathon demo layout.

2. **Approach 2: Streamlit Native `pages/` Multi-Page Directory (`app.py` + `pages/1_*.py` ... `8_*.py`)**
   - **Trade-off:** Automatic routing, but numeric filename prefixes feel rigid and sharing custom sidebar status cards across pages is less seamless.

3. **Approach 3: Single-File `app.py` Prototype**
   - **Trade-off:** Fast for a tiny script, but rapidly becomes hundreds of tangled lines once PyMuPDF, Claude, SQLite, NetworkX, and Plotly are added—harder to learn and test incrementally.

---

## 5. Community Workshop Permit Domain Model

Canonical fields evaluated for every **Community Workshop Permit** case:

| Field Key | Type | Required | Description |
|---|---|---|---|
| `applicant_name` | `str` | Yes | Organizer / host full name |
| `workshop_title` | `str` | Yes | Workshop name & activity |
| `event_date` | `str` (YYYY-MM-DD) | Yes | Proposed workshop date |
| `venue_name` | `str` | Yes | Community space / hall name |
| `expected_attendees` | `int` | Yes | Estimated participant count |
| `venue_capacity` | `int` | Yes | Maximum allowed venue occupancy |
| `safety_checklist_signed` | `bool` | Yes | First-aid & fire-exit checklist confirmed |
| `amplified_audio` | `bool` | No | Whether amplified sound is requested |
| `quiet_hours_compliant` | `bool` | Conditional | Required if `amplified_audio` is `True` |
| `liability_waiver_acknowledged` | `bool` | Yes | Community space rules acknowledged |

### Conflict Resolution (Milestone 4 & 6)
- When two documents report different values for the same canonical field, Nirnay records a `Conflict` linking the competing `EvidenceItem`s.
- Reviewers can **resolve** a conflict in `views/conflicts.py` by selecting the authoritative `EvidenceItem` and entering a brief justification note (`resolved`, `chosen_evidence_id`, `resolution_note`).
- `src/analyzer.py` and `src/decision_engine.py` evaluate downstream rules using the chosen authoritative value once resolved.
- Unresolved conflicts trigger `NEEDS REVIEW` and penalize the Evidence Reliability Indicator; resolved conflicts remain recorded in the immutable JSON audit trail (`original_conflicts` + `human_resolutions`).

### Decision Rules (Milestone 5)
1. **INSUFFICIENT EVIDENCE:** Any required field is missing (or conditional `quiet_hours_compliant` is missing when `amplified_audio` is `True`).
2. **NEEDS REVIEW:** All required fields exist, **but** one or more **unresolved** conflicts exist across documents, **or** the effective value has `expected_attendees > venue_capacity`, **or** `safety_checklist_signed` / `liability_waiver_acknowledged` is `False`, **or** `amplified_audio` is `True` and `quiet_hours_compliant` is `False`.
3. **APPROVE:** All required fields are present, zero unresolved conflicts exist, `expected_attendees <= venue_capacity`, safety checklist and waiver are confirmed, and quiet-hours rule (if applicable) passes.

### Evidence Reliability Indicator (Milestone 5)
A transparent `0–100%` heuristic indicator computed from:
- Field completeness ratio
- Number of unresolved cross-document conflicts (penalty per conflict)
- Source document diversity / corroboration (bonus when key facts are corroborated across documents)
Always displayed with an explicit disclaimer: *"Heuristic evidence reliability indicator based on completeness and consistency—not a statistical probability."*

---

## 6. Repository Structure

```text
SpectoV/
├── app.py                     # Main Streamlit entry point ("Nirnay") & 8-page router
├── requirements.txt           # Pinned/clean project dependencies
├── .gitignore                 # Ignore .env, __pycache__, *.db, .venv
├── .env.example               # Placeholder for ANTHROPIC_API_KEY
├── README.md                  # Beginner-friendly setup & run instructions
├── views/                     # 8 Streamlit UI view modules
│   ├── __init__.py
│   ├── home.py                # 1. Home Dashboard
│   ├── upload.py              # 2. Document Upload
│   ├── evidence.py            # 3. Evidence Analysis
│   ├── conflicts.py           # 4. Conflict Detection
│   ├── decision.py            # 5. Decision Report
│   ├── graph.py               # 6. Evidence Relationship Graph
│   ├── history.py             # 7. Audit History
│   └── feedback.py            # 8. Outcome Feedback
├── src/                       # Core logic modules (added incrementally)
│   ├── __init__.py
│   ├── models.py              # Shared dataclasses & Community Workshop Permit schema
│   └── ...                    # extractor.py, ai_extractor.py, analyzer.py, decision_engine.py, audit.py, database.py, graph_builder.py
├── data/
│   └── sample_docs/           # Fictional Community Workshop Permit sample files
└── tests/                     # Unit & smoke tests per milestone
    └── test_smoke.py
```

---

## 7. Incremental Build Milestones

Each milestone gets its own focused implementation plan and is built, explained, and tested before starting the next (Builder Call #1):

1. **Milestone 1 (Current First Task):**
   - Initialize clean project structure (`app.py`, `views/`, `src/`, `data/sample_docs/`, `tests/`, `requirements.txt`, `.gitignore`, `.env.example`, `README.md`).
   - Build the basic **Nirnay** Streamlit dashboard with neutral professional styling, sidebar navigation across all 8 views, workflow overview on Home, active case status card, and clear "coming in next step" previews on unbuilt tabs.
   - Verify `streamlit run app.py` launches cleanly and smoke tests pass.
2. **Milestone 2 — Document Upload & Text Extraction:**
   - Install `pymupdf`; implement `src/extractor.py` (PDF page-by-page + TXT extraction with provenance) and `views/upload.py`; add fictional sample Community Workshop Permit `.txt`/`.pdf` cases.
3. **Milestone 3 — AI Evidence Extraction (Claude API):**
   - Install `anthropic` and `python-dotenv`; implement `src/ai_extractor.py` returning structured `EvidenceItem` records with exact quotes and page references, plus a deterministic fixture-backed fallback for bundled `data/sample_docs/` when `ANTHROPIC_API_KEY` is absent (Builder Call #2 — custom uploads require Claude API); wire `views/evidence.py`.
4. **Milestone 4 — Conflict Detection, Resolution & Missing Info:**
   - Implement `src/analyzer.py` to compare extracted values per field across documents, flag missing required fields, and support conflict resolution state (`resolved`, `chosen_evidence_id`, `resolution_note`); wire `views/conflicts.py` with resolution controls.
5. **Milestone 5 — Rule-Based Decision Engine & Reliability Indicator:**
   - Implement `src/decision_engine.py` (`APPROVE`, `NEEDS REVIEW`, `INSUFFICIENT EVIDENCE`) evaluating effective (post-resolution) values, rule trace, heuristic reliability %, and uncertainty explanation; wire `views/decision.py`.
6. **Milestone 6 — JSON Audit Trail & SQLite History:**
   - Implement `src/audit.py` and `src/database.py` to store **immutable** JSON audit snapshots (including both original conflicts and human resolutions) and attach Outcome Feedback by `audit_id` (Builder Call #3); wire `views/history.py` with JSON export.
7. **Milestone 7 — Evidence Relationship Graph:**
   - Install `networkx` and `plotly`; implement `src/graph_builder.py` (Document → Evidence → Field → Conflict [resolved vs. unresolved] / Decision nodes); wire `views/graph.py`.
8. **Milestone 8 — Outcome Feedback Loop:**
   - Extend `src/database.py` and wire `views/feedback.py` to record verified outcomes, compare predicted vs actual, categorize failure causes, and chart reliability accuracy over time with Plotly.

---

## 8. Builder / Design Calls & What Is Left to the Builder

**Design Calls Made (confirm or adjust before planning):**
1. **Per-milestone planning:** We write and execute the detailed plan for **Milestone 1** first, then plan each subsequent milestone after verifying the previous one.
2. **Offline sample mode (Milestone 3):** Bundled `data/sample_docs/` fixtures work deterministically without an API key; arbitrary uploaded files require `ANTHROPIC_API_KEY`.
3. **Immutable audit snapshots (Milestone 6):** `Audit History` saves immutable JSON audit snapshots (with JSON download and `audit_id`-linked feedback); changing documents creates a new audit run rather than mutating old logs.

**Left to the Builder:**
- Exact neutral color palette hex tokens and CSS card spacing in `app.py`.
- Exact wording of fictional sample Community Workshop Permit documents in `data/sample_docs/`.
- SQLite schema column types and migration helper details in Milestone 6.
- Internal helper function names inside each `src/` module.
