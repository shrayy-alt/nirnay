"""Immutable SQLite audit-log persistence for Nirnay."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator
import uuid

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "nirnay_audit.db"

VALID_OUTCOMES: tuple[str, ...] = (
    "APPROVE",
    "NEEDS REVIEW",
    "INSUFFICIENT EVIDENCE",
)

FAILURE_STAGES: tuple[str, ...] = (
    "None (Matched)",
    "Missing Document",
    "Extraction Error",
    "Conflict Resolution",
    "Rule Gap",
    "Other",
)


@contextmanager
def _connect(db_path: Path | str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with row factory and guarantee closure on Windows."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Create the immutable audit_logs and outcome_feedback tables if absent."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                audit_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                scenario_name TEXT NOT NULL,
                decision_outcome TEXT NOT NULL,
                reliability_pct INTEGER,
                created_at TEXT NOT NULL,
                audit_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS outcome_feedback (
                feedback_id TEXT PRIMARY KEY,
                audit_id TEXT NOT NULL,
                predicted_outcome TEXT NOT NULL,
                actual_outcome TEXT NOT NULL,
                matched INTEGER NOT NULL,
                failure_stage TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def save_audit_record(
    record: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> str:
    """Persist an immutable JSON audit snapshot and return its audit_id."""
    init_db(db_path)
    audit_id = str(record["audit_id"])
    reliability_pct = record.get("confidence_indicator", {}).get("reliability_pct")
    audit_json = json.dumps(record, indent=2, ensure_ascii=False)

    try:
        with _connect(db_path) as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (
                    audit_id,
                    case_id,
                    scenario_name,
                    decision_outcome,
                    reliability_pct,
                    created_at,
                    audit_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    str(record.get("case_id", "")),
                    str(record.get("scenario_name", "")),
                    str(record.get("decision_generated", "")),
                    reliability_pct,
                    str(record.get("timestamp", "")),
                    audit_json,
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(
            f"Audit record '{audit_id}' already exists and cannot be overwritten."
        ) from exc

    return audit_id


def list_audit_records(
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Return summary rows for all saved audit snapshots, newest first."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT audit_id, case_id, scenario_name, decision_outcome,
                   reliability_pct, created_at
            FROM audit_logs
            ORDER BY created_at DESC, rowid DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_audit_record(
    audit_id: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Fetch and deserialize a single immutable audit snapshot by audit_id."""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT audit_json FROM audit_logs WHERE audit_id = ?",
            (audit_id,),
        ).fetchone()
    if row is None:
        return None
    return json.loads(row["audit_json"])


def save_feedback(
    audit_id: str,
    actual_outcome: str,
    failure_stage: str,
    notes: str = "",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> str:
    """Record a verified post-decision outcome against a saved audit snapshot."""
    init_db(db_path)
    audit_record = get_audit_record(audit_id, db_path)
    if audit_record is None:
        raise ValueError(f"Audit ID '{audit_id}' was not found in Audit History.")

    if actual_outcome not in VALID_OUTCOMES:
        raise ValueError(f"Invalid verified outcome '{actual_outcome}'.")

    if failure_stage not in FAILURE_STAGES:
        raise ValueError(f"Invalid failure stage '{failure_stage}'.")

    predicted_outcome = str(audit_record.get("decision_generated", ""))
    matched = predicted_outcome == actual_outcome
    if not matched and failure_stage == "None (Matched)":
        raise ValueError(
            "Please select where the decision process failed when the outcome did not match."
        )

    feedback_id = f"FB-{uuid.uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO outcome_feedback (
                feedback_id,
                audit_id,
                predicted_outcome,
                actual_outcome,
                matched,
                failure_stage,
                notes,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feedback_id,
                audit_id,
                predicted_outcome,
                actual_outcome,
                1 if matched else 0,
                failure_stage,
                notes.strip(),
                created_at,
            ),
        )
    return feedback_id


def list_feedback(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all recorded outcome feedback entries, newest first."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT feedback_id, audit_id, predicted_outcome, actual_outcome,
                   matched, failure_stage, notes, created_at
            FROM outcome_feedback
            ORDER BY created_at DESC, rowid DESC
            """
        ).fetchall()
    return [
        {**dict(row), "matched": bool(row["matched"])}
        for row in rows
    ]


def compute_feedback_stats(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Compute agreement accuracy and failure-stage counts across feedback records."""
    rows = list_feedback(db_path)
    total = len(rows)
    if total == 0:
        return {
            "total": 0,
            "matched": 0,
            "mismatched": 0,
            "accuracy_pct": None,
            "failure_counts": {},
        }

    matched = sum(1 for row in rows if row["matched"])
    mismatched = total - matched
    failure_counts: dict[str, int] = {}
    for row in rows:
        if not row["matched"]:
            stage = str(row["failure_stage"])
            failure_counts[stage] = failure_counts.get(stage, 0) + 1

    return {
        "total": total,
        "matched": matched,
        "mismatched": mismatched,
        "accuracy_pct": round((matched / total) * 100.0, 1),
        "failure_counts": failure_counts,
    }
