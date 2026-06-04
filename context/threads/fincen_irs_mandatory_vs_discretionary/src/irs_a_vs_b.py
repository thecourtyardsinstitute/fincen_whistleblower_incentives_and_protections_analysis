"""
IRS §7623(a) discretionary vs §7623(b) mandatory track — per-claimant award divergence.

Reads the FROZEN comparative DB read-only (file:...?mode=ro) and derives, per FY:
  per-claimant award $ = awards_X_dollars / awards_X_count
  ratio = (b) per-claimant / (a) per-claimant
  count share, dollar share, realization rate (award $ / proceeds).

Dollar split (awards_a_dollars / awards_b_dollars) is populated only FY2021-2024
(4 rows). Awardee COUNTS (awards_a_count / awards_b_count) populate FY2017-2024
(8 rows). FY2015-2016 carry only totals. This is honest data absence, not a bug.

Output: data/irs_a_vs_b_per_claimant.csv

DESCRIPTIVE, NOT CAUSAL. The (a)/(b) split is statutory (26 U.S.C. 7623(b)(5):
proceeds in dispute > $2,000,000 AND, for individuals, gross income > $200,000),
so the gap is partly mechanical case-size routing, NOT proof discretion underpays.
A size/rate decomposition (see 01_findings.md) shows that on a log-share basis
~92% of the FY2024 multiplier is the mechanical case-size component; the
discretionary signal is the smaller realization-RATE component.
"""
import csv
import os
import sqlite3

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
DB = os.path.join(REPO, "02build", "wb.db")
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "irs_a_vs_b_per_claimant.csv")


def main():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute(
        """SELECT fiscal_year, awards_a_count, awards_a_dollars, proceeds_a,
                  awards_b_count, awards_b_dollars, proceeds_b,
                  total_awards_paid_count, total_awards_paid_dollars, total_proceeds
           FROM irs_annual_stats ORDER BY fiscal_year"""
    ).fetchall()
    con.close()

    hdr = ["fy", "a_count", "a_dollars", "a_proceeds", "a_per_claimant",
           "b_count", "b_dollars", "b_proceeds", "b_per_claimant",
           "ratio_b_over_a", "a_count_share_pct", "a_dollar_share_pct",
           "a_realization_pct", "b_realization_pct",
           "total_count", "total_dollars", "total_proceeds"]
    out_rows = []
    for (fy, ac, ad, ap, bc, bd, bp, tc, td, tp) in rows:
        a_pc = round(ad / ac) if ad and ac else None
        b_pc = round(bd / bc) if bd and bc else None
        ratio = round(b_pc / a_pc, 1) if (a_pc and b_pc) else None
        a_cnt_share = round(ac / (ac + bc) * 100, 1) if (ac and bc) else None
        a_dol_share = round(ad / (ad + bd) * 100, 1) if (ad and bd) else None
        a_real = round(ad / ap * 100, 1) if (ad and ap) else None
        b_real = round(bd / bp * 100, 1) if (bd and bp) else None
        out_rows.append([fy, ac, ad, ap, a_pc, bc, bd, bp, b_pc, ratio,
                         a_cnt_share, a_dol_share, a_real, b_real, tc, td, tp])

    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(out_rows)
    print(f"wrote {OUT} ({len(out_rows)} rows)")


if __name__ == "__main__":
    main()
