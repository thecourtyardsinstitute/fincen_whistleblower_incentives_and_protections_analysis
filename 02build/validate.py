"""Cross-reference scraped per-claimant counts against official annual totals.

Compares scraped row counts (one row per claimant in SEC and CFTC, one per
opinion in IRS) against the IRS publication's official
`total_awards_paid_count`.

Only IRS has official-source comparison data in this DB; SEC/CFTC publish
their orders directly via the listing and JSON API (which is what we scrape),
so the scraped count IS the official count for them.
"""

from pipeline.db import get_connection
from pipeline.logging_config import get_logger, setup_logging

log = get_logger(__name__)


def validate(conn=None):
    own_conn = conn is None
    if own_conn:
        conn = get_connection()

    print("\n=== Validation: Scraped Counts vs IRS Annual Reports ===\n")

    # Scraped counts per agency, per FY.
    sec_counts = conn.execute("""
        SELECT 'SEC' AS agency, fiscal_year, COUNT(*) AS scraped
        FROM sec_claimants
        WHERE fiscal_year IS NOT NULL
        GROUP BY fiscal_year
        ORDER BY fiscal_year
    """).fetchall()
    cftc_counts = conn.execute("""
        SELECT 'CFTC' AS agency, co.fiscal_year, COUNT(*) AS scraped
        FROM cftc_claimants cc
        JOIN cftc_orders co ON co.source_id = cc.order_source_id
        WHERE co.fiscal_year IS NOT NULL
        GROUP BY co.fiscal_year
        ORDER BY co.fiscal_year
    """).fetchall()
    irs_counts = conn.execute("""
        SELECT 'IRS' AS agency, fiscal_year, COUNT(*) AS scraped
        FROM irs_opinions
        WHERE fiscal_year IS NOT NULL AND is_whistleblower = 1
        GROUP BY fiscal_year
        ORDER BY fiscal_year
    """).fetchall()

    irs_official = conn.execute("""
        SELECT fiscal_year, total_awards_paid_count, source_document
        FROM irs_annual_stats
        WHERE total_awards_paid_count IS NOT NULL
        ORDER BY fiscal_year
    """).fetchall()
    irs_official_map = {
        row["fiscal_year"]: (row["total_awards_paid_count"], row["source_document"])
        for row in irs_official
    }

    print(f"{'Agency':<8} {'FY':<6} {'Scraped':>8} {'Official':>9} {'Delta':>7} {'%Delta':>8} {'Source'}")
    print("-" * 80)

    flagged = []

    # IRS rows: compare scraped Tax Court count vs official annual report.
    # Note: scraped IRS = Tax Court opinions (a small subset of all awards),
    # not total awards paid. The validation is a sanity check, not a
    # one-to-one count.
    for row in irs_counts:
        fy, scraped = row["fiscal_year"], row["scraped"]
        if fy in irs_official_map:
            off_count, source = irs_official_map[fy]
            delta = scraped - off_count
            pct = (delta / off_count * 100) if off_count else None
            flag = " !!!" if pct is not None and abs(pct) > 5 else ""
            pct_str = f"{pct:>+7.1f}%" if pct is not None else "   N/A"
            print(
                f"IRS      {fy:<6} {scraped:>8} {off_count:>9} {delta:>+7} {pct_str}{flag}  {source}"
            )
            if pct is not None and abs(pct) > 5:
                flagged.append(("IRS", fy, scraped, off_count, pct))
        else:
            print(f"IRS      {fy:<6} {scraped:>8} {'N/A':>9}")

    for row in sec_counts:
        print(f"SEC      {row['fiscal_year']:<6} {row['scraped']:>8} {'N/A':>9}")
    for row in cftc_counts:
        print(f"CFTC     {row['fiscal_year']:<6} {row['scraped']:>8} {'N/A':>9}")

    remaining_irs = set(irs_official_map.keys()) - {r["fiscal_year"] for r in irs_counts}
    for fy in sorted(remaining_irs):
        off_count, source = irs_official_map[fy]
        print(f"IRS      {fy:<6} {'0':>8} {off_count:>9} {-off_count:>+7}   MISSING  {source}")

    total_scraped = [
        ("SEC", conn.execute("SELECT COUNT(*) AS n FROM sec_claimants").fetchone()["n"]),
        ("CFTC orders", conn.execute("SELECT COUNT(*) AS n FROM cftc_orders").fetchone()["n"]),
        ("CFTC claimants", conn.execute("SELECT COUNT(*) AS n FROM cftc_claimants").fetchone()["n"]),
        ("IRS", conn.execute("SELECT COUNT(*) AS n FROM irs_opinions WHERE is_whistleblower=1").fetchone()["n"]),
        ("FTC", conn.execute("SELECT COUNT(*) AS n FROM ftc_cases").fetchone()["n"]),
        ("DOL", conn.execute("SELECT COUNT(*) AS n FROM oalj_decisions").fetchone()["n"]),
    ]
    print("\n--- Totals ---")
    for agency, n in total_scraped:
        print(f"  {agency}: {n} rows")

    if flagged:
        print(f"\n!!! {len(flagged)} IRS fiscal year(s) with >5% Tax-Court-vs-total discrepancy !!!")
        for agency, fy, sc, oc, pct in flagged:
            log.warning(
                "validation_flag",
                agency=agency, fiscal_year=fy,
                scraped=sc, official=oc, pct_delta=f"{pct:+.1f}%",
            )
    else:
        print("\nNo >5% IRS deltas flagged. (SEC/CFTC scraped = official since listing IS canonical.)")

    if own_conn:
        conn.close()

    return flagged


if __name__ == "__main__":
    setup_logging()
    validate()
