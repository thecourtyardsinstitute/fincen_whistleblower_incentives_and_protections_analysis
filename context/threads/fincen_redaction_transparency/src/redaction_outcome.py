"""
Redaction severity vs. outcome — the empirical base for the §1010.930(f) confidentiality comment.

Question: Is redaction severity correlated with award amount / award-vs-denial
status — i.e., does the agency redact MORE when it pays out (or when a decision is
controversial), beyond what protecting tipster identity requires?

READ-ONLY against the FROZEN wb.db. All derived outputs go to ../data/.

Honest scope (touch the data, state the confounds):
  - The `redactions` table is CFTC-ONLY (0 SEC rows) and `inferred_field` is 100% NULL,
    so the table cannot tell us WHAT was redacted (identity vs reasoning vs amount).
    That field-classification is the augmentation TODO, not something this script claims.
  - SEC redaction signal here is the per-claimant flag `award_pct_redacted`, which is
    mechanically conditional on having an award (denials have no % to redact). Reported
    AMONG awards only.
  - CFTC redaction COUNT is normalized per page and per 1k chars to rule out the
    "awards are just longer documents" confound.
"""
import sqlite3, json, statistics as st
from pathlib import Path

DB = Path(__file__).resolve().parents[4] / "02build" / "wb.db"
OUT = Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(exist_ok=True)

db = sqlite3.connect(DB)
c = db.cursor()
res = {}

# --- SEC: award-% redaction is near-universal among awards, ~0 among denials ---
sec = {}
for outcome, n, pct_red, dol_red in c.execute(
    "SELECT outcome, COUNT(*), SUM(award_pct_redacted), SUM(award_dollar_redacted) "
    "FROM sec_claimants GROUP BY outcome"):
    sec[outcome] = {"n": n, "award_pct_redacted": pct_red, "award_dollar_redacted": dol_red,
                    "pct_redacted_share": round((pct_red or 0) / n, 4)}
res["sec_field_redaction_by_outcome"] = sec

# --- CFTC: redaction COUNT per order, normalized, split by whether the order paid anyone ---
rows = list(c.execute(
    "SELECT o.source_id, COALESCE(o.redaction_count,0), o.page_count, LENGTH(o.raw_text), "
    "(SELECT MAX(CASE WHEN cl.outcome='awarded' THEN 1 ELSE 0 END) "
    " FROM cftc_claimants cl WHERE cl.order_source_id=o.source_id) "
    "FROM cftc_orders o"))


def summarize(group, label):
    red = [r[1] for r in group]
    perpg = [r[1] / r[2] for r in group if r[2]]
    per1k = [r[1] / (r[3] / 1000) for r in group if r[3]]
    pages = [r[2] for r in group if r[2]]
    return {
        "label": label, "n_orders": len(group),
        "median_redactions": st.median(red),
        "median_redactions_per_page": round(st.median(perpg), 3),
        "median_redactions_per_1k_char": round(st.median(per1k), 3),
        "median_pages": st.median(pages),
    }


award_orders = [r for r in rows if r[4] == 1]
deny_orders = [r for r in rows if r[4] == 0]
res["cftc_redaction_intensity_by_award_status"] = {
    "award_orders": summarize(award_orders, "has >=1 award"),
    "deny_only_orders": summarize(deny_orders, "no awards"),
    "ratio_per_page": round(
        summarize(award_orders, "")["median_redactions_per_page"]
        / summarize(deny_orders, "")["median_redactions_per_page"], 2),
}

# --- Caveats baked into the artifact so no one over-reads it ---
res["_caveats"] = {
    "redactions_table_scope": "CFTC-only; 0 SEC rows; redaction_type all 'text_placeholder'",
    "inferred_field": "100% NULL — table does NOT classify what was redacted (the augmentation TODO)",
    "causality": "DESCRIPTIVE correlation only; redaction count is a proxy for severity, not a field-level census",
    "sec_pct_redacted": "mechanically conditional on being awarded (denials have no % to redact)",
}

(OUT / "redaction_outcome_stats.json").write_text(json.dumps(res, indent=2))
print(json.dumps(res, indent=2))
