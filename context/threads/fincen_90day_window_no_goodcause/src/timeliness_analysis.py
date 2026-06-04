"""
Evidence for the §1010.930(d)(1) 90-day-no-good-cause comment.

Question: FinCEN imposes a flat 90-day award-application clock with NO waiver/
good-cause provision. SEC's deadline (21F-10(b)) looks identical, but SEC pairs it
with Rule 21F-8(a) waiver-on-extraordinary-circumstances authority, which the
Commission actively applies. How costly is the clock at the SEC, and how often does
the SEC reach for its waiver valve?

READ-ONLY over frozen wb.db. Output -> ../data/timeliness_stats.json.
Descriptive only: the SEC corpus is the realized record of a 90-day-clock-plus-waiver
regime; FinCEN copies the clock without the waiver.
"""
import sqlite3, json, re
from pathlib import Path

DB = Path(__file__).resolve().parents[4] / "02build" / "wb.db"
OUT = Path(__file__).resolve().parents[1] / "data" / "timeliness_stats.json"
OUT.parent.mkdir(exist_ok=True)

db = sqlite3.connect(DB)
c = db.cursor()
res = {}

# Denial taxonomy (where untimeliness sits)
res["sec_denial_category"] = {
    (v or "NULL"): n for v, n in c.execute(
        "SELECT denial_category, COUNT(*) FROM sec_claimants WHERE outcome='denied' "
        "GROUP BY denial_category ORDER BY 2 DESC")}
res["sec_total_denied"] = c.execute(
    "SELECT COUNT(*) FROM sec_claimants WHERE outcome='denied'").fetchone()[0]

# The waiver doctrine: how many untimely orders engage an equitable-exception analysis
EQUITY = (r"beyond the claimant|attorney misconduct|serious illness|extraordinary "
          r"circumstances|equitabl|21F-8\(a\)|circumstances beyond|waive")
untimely = list(c.execute(
    "SELECT claimant_id, denial_reason_text, factor_section_text "
    "FROM sec_claimants WHERE denial_category='untimely'"))
eng = [cid for cid, d, f in untimely
       if re.search(EQUITY, " ".join(x for x in (d, f) if x) or "", re.I)]
res["sec_untimely_denials"] = len(untimely)
res["sec_untimely_engaging_waiver_doctrine"] = len(eng)

# Across the whole corpus: how often is the waiver valve discussed, by outcome
for outc in ("awarded", "denied"):
    rows = list(c.execute(
        "SELECT denial_reason_text, factor_section_text FROM sec_claimants "
        "WHERE outcome=?", (outc,)))
    n = sum(1 for d, f in rows
            if re.search(r"21F-8\(a\)|waiv|extraordinary circumstances|beyond the claimant",
                         " ".join(x for x in (d, f) if x) or "", re.I))
    res[f"sec_{outc}_orders_discussing_waiver"] = {"hits": n, "of": len(rows)}

# Representative verbatim quotes (the SEC's articulated standard)
quotes = []
for cid, d, f in untimely:
    blob = re.sub(r"\s+", " ", " ".join(x for x in (d, f) if x) or "")
    m = re.search(r".{0,40}(beyond the claimant.{0,80}control|attorney misconduct"
                  r"|extraordinary circumstances.{0,60}waiv|21F-8\(a\)).{0,120}", blob, re.I)
    if m:
        quotes.append({"claimant_id": cid, "quote": m.group(0).strip()})
res["representative_quotes"] = quotes[:6]

res["_notes"] = {
    "premise_correction": "SEC Rule 21F-10(b)'s 90-day deadline has NO tolling text; "
        "the waiver valve is Rule 21F-8(a) ('waive any of these procedures based upon a "
        "showing of extraordinary circumstances'), applied via SEC adjudicatory orders "
        "(the 'beyond the claimant's control' doctrine). FinCEN's NPRM has NO analog.",
    "scope": "Descriptive: realized SEC record of a 90-day-clock-plus-21F-8(a)-waiver "
        "regime. No tip/NoCA timestamps in the DB, so we cannot compute per-claimant "
        "lateness; the count is denial-ground coding, a floor.",
}

OUT.write_text(json.dumps(res, indent=2))
print(json.dumps(res, indent=2))
