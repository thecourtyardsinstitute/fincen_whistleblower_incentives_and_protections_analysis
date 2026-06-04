"""
COVERAGE EXPORT — answer "does the 90-day analysis cover ALL orders, not just the
70 pre-coded `untimely` denials?"

The prior denominator work (denial_ground_extraction.py) only read the 70 SEC
denials the frozen schema had already labeled denial_category='untimely'. But the
90-day Form WB-APP clock (Rule 21F-10(b), the §1010.930(d)(1) analog) can be an
operative denial ground in orders the coder filed under OTHER categories
(no_nexus, original_information_failed, etc.). To make the count a true corpus-wide
floor, we first regex-prefilter EVERY denied claimant for 90-day language, then hand
the candidates to an LLM workflow (coverage_workflow) that reads each order and
decides whether the 90-day clock is an operative ground.

This script only does the cheap, deterministic prefilter + export. READ-ONLY over
frozen wb.db. Output -> ../data/coverage_candidates.jsonl (shippable; public order
text) and a small ../data/coverage_prefilter_summary.json.
"""
import sqlite3, re, json
from pathlib import Path

DB = Path(__file__).resolve().parents[4] / "02build" / "wb.db"
OUT_JSONL = Path(__file__).resolve().parents[1] / "data" / "coverage_candidates.jsonl"
OUT_SUMMARY = Path(__file__).resolve().parents[1] / "data" / "coverage_prefilter_summary.json"

# Broad prefilter: anything that *could* be the 90-day WB-APP clock. Over-inclusive
# on purpose — the LLM pass downstream rejects context-only / false-positive hits.
RE90 = re.compile(
    r"ninety \(90\)|within 90 days|90-?day|after the deadline|untimely award application|"
    r"untimely whistleblower award|late-?filed|late filing|time-?barred under rule 21f-10|"
    r"failure to timely file|by the deadline|21f-10\(a\)|21f-10\(b\)|wb-?app within|"
    r"filing deadline|timely file|did not.{0,20}timely|submitted.{0,30}untimely",
    re.I)

# The 70 already adjudicated in denial_ground_extraction.py (so the workflow can flag
# which candidates are NEW vs. re-confirmations).
PRIOR_70_SQL = "SELECT claimant_id FROM sec_claimants WHERE denial_category='untimely'"


def main():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    prior70 = {r[0] for r in db.execute(PRIOR_70_SQL)}

    rows = list(db.execute(
        "SELECT claimant_id, outcome, denial_category, denial_reason_text, factor_section_text "
        "FROM sec_claimants WHERE outcome='denied' ORDER BY claimant_id"))

    cands = []
    for cid, outcome, cat, d, f in rows:
        blob = " ".join(x for x in (d, f) if x)
        if RE90.search(blob):
            cands.append({
                "claimant_id": cid,
                "outcome": outcome,
                "denial_category": cat or "NULL",
                "in_prior_untimely_70": cid in prior70,
                "text": re.sub(r"\s+", " ", blob).strip(),
            })

    OUT_JSONL.parent.mkdir(exist_ok=True)
    with OUT_JSONL.open("w", encoding="utf-8") as fh:
        for r in cands:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    from collections import Counter
    by_cat = Counter(r["denial_category"] for r in cands)
    new = [r["claimant_id"] for r in cands if not r["in_prior_untimely_70"]]
    summary = {
        "total_sec_denied": len(rows),
        "candidates_with_90day_language": len(cands),
        "by_denial_category": dict(by_cat),
        "in_prior_untimely_70": sum(1 for r in cands if r["in_prior_untimely_70"]),
        "NEW_outside_prior_70": len(new),
        "new_claimant_ids": new,
        "_note": "Prefilter is over-inclusive; the LLM coverage pass decides operativeness.",
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
