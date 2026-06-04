"""Redaction analysis: density, trends, field-level breakdown across SEC and CFTC."""

import sys

import polars as pl

from pipeline.constants import DB_PATH
from pipeline.logging_config import get_logger, setup_logging

log = get_logger(__name__)


def _safe_print(s: str) -> None:
    """Print honouring stdout's encoding without crashing on legacy cp1252.

    Polars' table output uses box-drawing characters that crash cp1252
    (default Windows console). Replace unencodable chars instead of dying.
    """
    enc = (getattr(sys.stdout, "encoding", None) or "utf-8")
    if enc.lower() in ("cp1252", "windows-1252"):
        s = s.encode(enc, errors="replace").decode(enc)
    print(s)


def _query_or_skip(uri: str, sql: str, empty_msg: str) -> None:
    try:
        df = pl.read_database_uri(sql, uri)
    except Exception as e:
        print(f"  Query failed: {e}")
        return
    if len(df) > 0:
        _safe_print(str(df))
    else:
        print(f"  {empty_msg}")


def run_redaction_analysis(db_path=DB_PATH):
    uri = f"sqlite:///{db_path}"

    print("\n=== Redaction Analysis ===\n")

    # 1. Redaction observations per agency.
    print("--- 1. Redaction Observation Counts ---")
    _query_or_skip(
        uri,
        """
        SELECT agency, COUNT(*) AS total_observations,
               COUNT(DISTINCT source_id) AS distinct_docs,
               COUNT(DISTINCT redaction_type) AS types_seen
        FROM redactions
        GROUP BY agency
        """,
        "No redactions ingested yet.",
    )

    # 2. CFTC redaction density per order.
    print("\n--- 2. CFTC Redaction Density (markers per order) ---")
    _query_or_skip(
        uri,
        """
        SELECT results_from_json AS outcome,
               COUNT(*) AS n_docs,
               ROUND(AVG(redaction_count), 1) AS avg_redactions_per_doc,
               MAX(redaction_count) AS max_redactions
        FROM cftc_orders
        GROUP BY results_from_json
        """,
        "No CFTC orders ingested yet.",
    )

    # 3. SEC redaction-flag rates across claimant outcomes.
    print("\n--- 3. SEC Redaction-Flag Rates ---")
    _query_or_skip(
        uri,
        """
        SELECT outcome,
               COUNT(*) AS total,
               SUM(award_pct_redacted) AS pct_redacted_count,
               SUM(award_dollar_redacted) AS dollar_redacted_count,
               ROUND(100.0 * SUM(award_pct_redacted) / COUNT(*), 1) AS pct_redacted_rate
        FROM sec_claimants
        WHERE outcome IS NOT NULL
        GROUP BY outcome
        """,
        "No SEC claimant data yet.",
    )

    # 4. Redaction-type breakdown.
    print("\n--- 4. Redaction Types Observed (CFTC) ---")
    _query_or_skip(
        uri,
        """
        SELECT redaction_type, COUNT(*) AS observations
        FROM redactions
        WHERE agency = 'CFTC'
        GROUP BY redaction_type
        ORDER BY observations DESC
        """,
        "No CFTC redactions ingested yet.",
    )

    print("\n=== Redaction Analysis Complete ===")


if __name__ == "__main__":
    setup_logging()
    run_redaction_analysis()
