#!/usr/bin/env python
"""
Verified spine for the originality-gate comment: the SEC's OWN coded denial grounds
(sec_claimants.denial_category) — a clean DESCRIPTIVE count (the SEC's stated reasons),
NOT a predictive/extracted feature, so leakage problems in predictive-feature
modeling do not apply here.

Reads FROZEN 02build/wb.db (query-only). Writes data/denial_category_stats.json.
"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
DB = os.path.join(REPO, "02build", "wb.db")
OUT = os.path.normpath(os.path.join(HERE, "..", "data", "denial_category_stats.json"))


def main():
    c = sqlite3.connect(DB)
    outcome = dict(c.execute("SELECT outcome, COUNT(*) FROM sec_claimants GROUP BY outcome").fetchall())
    cats = dict(c.execute(
        "SELECT denial_category, COUNT(*) FROM sec_claimants WHERE outcome='denied' "
        "GROUP BY denial_category").fetchall())
    denied = sum(cats.values())
    orig_nexus = cats.get("no_nexus", 0) + cats.get("original_information_failed", 0)
    out = {
        "source": "02build/wb.db sec_claimants (FROZEN)",
        "outcome_distribution": {str(k): v for k, v in outcome.items()},
        "denied_total": denied,
        "denial_category": {str(k): v for k, v in cats.items()},
        "originality_or_nexus_denials": orig_nexus,
        "originality_or_nexus_share_of_denials": round(orig_nexus / denied, 3),
        "notes": (
            "no_nexus (530) = Rule 21F-4(c) 'led to successful enforcement' failure; "
            "original_information_failed (133) = Rule 21F-4(b)/(a)(8) originality failure. "
            "Together 663/798 = 83.1% of SEC denials. untimely=70 (8.8%). These are the SEC's "
            "OWN stated denial grounds (descriptive), independent of leakage-prone predictive/"
            "extracted features. SEC is a securities program -> descriptive, does "
            "not cleanly generalize to AML; framed as a cross-program contrast."),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
