"""Immutable SQLite audit-log persistence for Nirnay."""

from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "nirnay_audit.db"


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
    """Create the immutable audit_logs table if it does not yet exist."""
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
