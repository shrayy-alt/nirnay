# Nirnay

**AI-Powered Evidence Verification & Decision Auditing System**  
Built for the **TrustChain AI** problem statement at SpectoV National Hackathon 2026.

## Overview

**Nirnay** evaluates fictional, low-stakes **Community Workshop Permit** applications step by step:
1. Upload supporting PDF/TXT documents with page provenance.
2. Extract structured evidence facts with exact source references.
3. Detect cross-document conflicts (with reviewer conflict resolution) and missing fields.
4. Run transparent rule-based decisions (`APPROVE`, `NEEDS REVIEW`, `INSUFFICIENT EVIDENCE`) with an honest heuristic reliability indicator.
5. Save immutable JSON audit logs in SQLite and track post-decision outcome feedback.

## Project Structure

```text
SpectoV/
├── app.py                  # Main Streamlit entry point & 8-page navigation
├── requirements.txt        # Python dependencies
├── views/                  # 8 modular Streamlit UI pages
├── src/                    # Core Python domain models & logic modules
├── data/sample_docs/       # Fictional Community Workshop Permit sample docs
└── tests/                  # Automated unit & UI smoke tests
```

## Quick Start

Run the Streamlit dashboard:

```bash
streamlit run app.py
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```
