"""Cross-agency program comparison: awards, recoveries, trends."""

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


def _query_or_skip(uri: str, label: str, sql: str, empty_msg: str) -> None:
    try:
        df = pl.read_database_uri(sql, uri)
    except Exception as e:
        print(f"  Query failed: {e}")
        return
    if len(df) > 0:
        _safe_print(str(df))
    else:
        print(f"  {empty_msg}")


def run_comparison(db_path=DB_PATH):
    uri = f"sqlite:///{db_path}"

    print("\n=== Cross-Agency Program Comparison ===\n")

    # 1. IRS annual stats (the only agency with separate annual aggregates).
    print("--- 1. IRS Annual Awards & Recoveries (from Publication 5241) ---")
    _query_or_skip(
        uri,
        "irs_annual_stats",
        """
        SELECT fiscal_year, total_awards_paid_count, total_awards_paid_dollars,
               total_proceeds, source_document
        FROM irs_annual_stats
        ORDER BY fiscal_year
        """,
        "No IRS annual stats loaded yet.",
    )

    # 2. Per-agency row counts in the new flat schema.
    print("\n--- 2. Per-Agency Row Counts ---")
    _query_or_skip(
        uri,
        "row_counts",
        """
        SELECT 'SEC' AS agency, COUNT(*) AS rows FROM sec_claimants
        UNION ALL
        SELECT 'CFTC orders' AS agency, COUNT(*) AS rows FROM cftc_orders
        UNION ALL
        SELECT 'CFTC claimants' AS agency, COUNT(*) AS rows FROM cftc_claimants
        UNION ALL
        SELECT 'IRS' AS agency, COUNT(*) AS rows FROM irs_opinions
        UNION ALL
        SELECT 'FTC' AS agency, COUNT(*) AS rows FROM ftc_cases
        UNION ALL
        SELECT 'DOL' AS agency, COUNT(*) AS rows FROM oalj_decisions
        """,
        "No agency rows yet.",
    )

    # 3. SEC claimant outcomes.
    print("\n--- 3. SEC Claimant Outcomes ---")
    _query_or_skip(
        uri,
        "sec_outcomes",
        """
        SELECT outcome, COUNT(*) AS count,
               ROUND(AVG(award_pct_low), 1) AS avg_pct_low,
               ROUND(AVG(award_pct_high), 1) AS avg_pct_high,
               COUNT(award_dollar) AS with_dollar_amount,
               ROUND(AVG(award_dollar), 0) AS avg_dollar_award
        FROM sec_claimants
        GROUP BY outcome
        """,
        "No SEC claimant data yet.",
    )

    # 4. CFTC claimant outcomes (per-claimant denominator).
    print("\n--- 4. CFTC Claimant Outcomes ---")
    _query_or_skip(
        uri,
        "cftc_outcomes",
        """
        SELECT cc.outcome, COUNT(*) AS count,
               ROUND(AVG(cc.award_pct_low), 1) AS avg_pct_low,
               ROUND(AVG(cc.award_dollar), 0) AS avg_dollar_award,
               ROUND(AVG(co.sanctions_collected), 0) AS avg_sanctions_per_order
        FROM cftc_claimants cc
        JOIN cftc_orders co ON co.source_id = cc.order_source_id
        GROUP BY cc.outcome
        """,
        "No CFTC data yet.",
    )

    # 5. FTC enforcement (control case, no WB program).
    print("\n--- 5. FTC Enforcement Cases (Control -- No WB Program) ---")
    _query_or_skip(
        uri,
        "ftc_cases",
        """
        SELECT case_type, bureau, COUNT(*) AS count,
               MIN(fiscal_year) AS from_fy, MAX(fiscal_year) AS to_fy
        FROM ftc_cases
        WHERE case_type IS NOT NULL
        GROUP BY case_type, bureau
        ORDER BY count DESC
        """,
        "No FTC enforcement data yet.",
    )

    # 6. DOL OALJ decision outcomes.
    print("\n--- 6. DOL OALJ Decision Outcomes ---")
    _query_or_skip(
        uri,
        "dol_outcomes",
        """
        SELECT statute, outcome, COUNT(*) AS count
        FROM oalj_decisions
        WHERE statute IS NOT NULL
        GROUP BY statute, outcome
        ORDER BY statute, count DESC
        """,
        "No DOL OALJ data yet.",
    )

    # 7. IRS Tax Court outcomes (the only public individual signal).
    print("\n--- 7. IRS Tax Court Whistleblower Outcomes ---")
    _query_or_skip(
        uri,
        "irs_opinions_outcomes",
        """
        SELECT outcome, COUNT(*) AS count
        FROM irs_opinions
        WHERE is_whistleblower = 1 AND outcome IS NOT NULL
        GROUP BY outcome
        ORDER BY count DESC
        """,
        "No IRS Tax Court data yet.",
    )

    print("\n=== Comparison Complete ===")


if __name__ == "__main__":
    setup_logging()
    run_comparison()
