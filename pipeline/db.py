"""SQLite helpers: connection, upsert, pipeline tracking."""

import json
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .constants import DB_PATH
from .logging_config import get_logger

log = get_logger(__name__)


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    # WAL serializes writers; concurrent per-agency ingests write to disjoint
    # tables but still contend on the file lock. busy_timeout makes a blocked
    # writer wait (up to 30s) for the lock instead of raising "database is locked".
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.row_factory = sqlite3.Row
    return conn


def document_exists(conn: sqlite3.Connection, agency: str, source_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM documents WHERE agency = ? AND source_id = ?",
        (agency, source_id),
    ).fetchone()
    return row is not None


def get_document_id(conn: sqlite3.Connection, agency: str, source_id: str) -> int | None:
    row = conn.execute(
        "SELECT document_id FROM documents WHERE agency = ? AND source_id = ?",
        (agency, source_id),
    ).fetchone()
    return row["document_id"] if row else None


def upsert_document(conn: sqlite3.Connection, agency: str, source_id: str, **fields) -> int:
    """Insert or update a document, returning document_id."""
    existing_id = get_document_id(conn, agency, source_id)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if existing_id is not None:
        sets = ", ".join(f"{k} = ?" for k in fields)
        vals = list(fields.values()) + [now, existing_id]
        conn.execute(
            f"UPDATE documents SET {sets}, updated_at = ? WHERE document_id = ?",
            vals,
        )
        conn.commit()
        return existing_id

    fields["agency"] = agency
    fields["source_id"] = source_id
    fields["ingested_at"] = now
    fields["updated_at"] = now
    cols = ", ".join(fields.keys())
    placeholders = ", ".join("?" for _ in fields)
    cur = conn.execute(
        f"INSERT INTO documents ({cols}) VALUES ({placeholders})",
        list(fields.values()),
    )
    conn.commit()
    return cur.lastrowid


def bulk_insert_redactions(
    conn: sqlite3.Connection,
    document_id: int,
    redactions: list[dict],
) -> int:
    """Insert redaction observations, returning count inserted."""
    if not redactions:
        return 0
    for r in redactions:
        r["document_id"] = document_id
    cols = list(redactions[0].keys())
    placeholders = ", ".join("?" for _ in cols)
    col_str = ", ".join(cols)
    conn.executemany(
        f"INSERT INTO redactions ({col_str}) VALUES ({placeholders})",
        [tuple(r[c] for c in cols) for r in redactions],
    )
    conn.execute(
        "UPDATE documents SET redaction_count = ? WHERE document_id = ?",
        (len(redactions), document_id),
    )
    conn.commit()
    return len(redactions)


def _current_git_sha() -> str | None:
    """Return the short HEAD SHA, or None if git is unavailable.

    Logs a structured warning when git fails (e.g. running outside the repo)
    so the absence of git_sha in pipeline_runs has a documented cause and
    isn't silently swallowed.
    """
    try:
        sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return sha or None
    except (subprocess.CalledProcessError, FileNotFoundError, OSError) as exc:
        log.warning("git_sha_unavailable", error=str(exc))
        return None


def record_pipeline_run(
    conn: sqlite3.Connection,
    agency: str,
    stage: str,
    status: str = "running",
) -> int:
    git_sha = _current_git_sha()
    cur = conn.execute(
        "INSERT INTO pipeline_runs (agency, stage, status, git_sha) VALUES (?, ?, ?, ?)",
        (agency, stage, status, git_sha),
    )
    conn.commit()
    return cur.lastrowid


def finish_pipeline_run(
    conn: sqlite3.Connection,
    run_id: int,
    status: str,
    processed: int = 0,
    skipped: int = 0,
    failed: int = 0,
    errors: list[str] | None = None,
):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        """UPDATE pipeline_runs
           SET finished_at = ?, status = ?,
               documents_processed = ?, documents_skipped = ?, documents_failed = ?,
               error_log = ?
           WHERE run_id = ?""",
        (now, status, processed, skipped, failed, json.dumps(errors or []), run_id),
    )
    conn.commit()
