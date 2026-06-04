"""Resolve per-claimant outcomes for CFTC mixed-outcome orders.

PROBLEM
-------
30 CFTC "Granted; Denied" whistleblower orders have 93 cftc_claimants rows still
labeled outcome='mixed' because the upstream singular-claimant regex could not
split plural-list dispositions (e.g. "the claims of Claimant 1, Claimant 5,
Claimant 7, and Claimant 8 are denied"). The order-level verdict
(results_from_json='Granted; Denied') is canonical and trusted; we only refine
the PER-CLAIMANT outcome.

METHOD (operative-disposition transcription + deterministic gate)
-----------------------------------------------------------------------------
The 30 operative dispositions were each transcribed in full from cftc_orders.raw_text
(the "ORDERED that ... By the Commission" block, plus the CRS recommendation
section where the operative ORDER omits a claimant). For each order the GRANT
claimant-number set and DENY claimant-number set were transcribed from the
operative ORDER language, WITH the verbatim evidence quote. This file encodes
those sets and then runs a deterministic COVERAGE GATE:

  - awarded_nums and denied_nums must be disjoint;
  - every DB 'mixed' claimant_number for the order must fall in awarded_nums,
    denied_nums, or be explicitly listed in ambiguous_nums.
  Any mixed row not covered -> resolved_outcome='ambiguous' (flagged, never
  guessed). The gate is what makes this reproducible/auditable rather than a
  bare assertion.

Heterogeneity handled (all observed in the real 30 orders):
  - plural deny lists: "claims of Claimant 1, Claimant 5, Claimant 7, and 8 are denied"
  - "All other claims are hereby denied" (24-WB-07): grant C1, deny the rest
  - operative ORDER omits a claimant but the CRS section denies them
    (22-WB-04 claimants 9 & 17; medium confidence, flagged)
  - generic single 'Claimant' row (num=null) for an internally multi-claimant
    order (18-WB-01, Docket 3/4/5): the one conflated/redacted row cannot carry
    a clean binary outcome -> ambiguous (upstream roster-parse defect, flagged)
  - numbering gaps (18-WB-02 roster {1,2,3,5}; 22-WB-04 roster {1..9,17})
  - duplicate phantom rows (none here at the mixed level; 22-WB-07-21 is NOT in
    the mixed set so irrelevant to this task)

Award % / $ are intentionally NOT extracted here (mostly redacted; out of scope
for the outcome split, and we do not invent numerics).
"""
import sqlite3, json, re, os, csv

DB = r"02build\wb.db"
OUTBASE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Operative dispositions transcribed from cftc_orders.raw_text (read in full).
# For each order: grant = set of claimant NUMBERS awarded, deny = set denied,
# ambiguous = numbers that genuinely cannot be cleanly assigned (flagged).
# 'generic' = True means the DB roster is a single num=null 'Claimant' row that
# conflates an internally-multi-claimant order (cannot split) -> ambiguous.
# 'quote' = verbatim evidence; 'deny_conf'/'grant_conf' default high unless noted.
# ---------------------------------------------------------------------------
DISPO = {
  "18-WB-01 - Public Order": {
    "generic": True,
    "quote": "ORDERED that Claimant #4 shall receive % of monetary sanctions ... and it is further ORDERED that Claimant #2's and Claimant #3's whistleblower award claims be, and hereby are, denied",
    "warning": "Order names Claimant #2,#3,#4 but DB has ONE generic num=null 'Claimant' row (upstream roster-parse collapsed a multi-claimant order). The single row cannot carry a per-claimant outcome.",
  },
  "18-WB-02 - Public Web Version - Signed": {
    "grant": {1}, "deny": {2,3,5},
    # roster is {1,2,3,5}; order grants Claimant 1, denies 2,3,4,5 (4 not in DB roster)
    "quote": "hereby ORDERED that Claimant [1] shall receive ...% ... and it is further ORDERED that the award claims of Claimant 2, Claimant 3, Claimant 4, and Claimant 5 be, and hereby are, denied",
  },
  "19-WB-01 - Public Version": {
    "grant": {1}, "deny": {2,3,4},
    # row 1 already 'awarded' in DB; mixed rows are 2,3,4. Order grants only C1; no other grant -> 2,3,4 denied.
    "quote": "ORDERED that Claimant 1 shall receive an award of ...% of the monetary sanctions collected ... (no other claimant granted; order results 'Granted; Denied')",
    "deny_conf": "medium",
    "warning": "Order explicitly grants only Claimant 1; Claimants 2,3,4 not granted and order is Granted;Denied, so treated denied. Deny not enumerated claimant-by-claimant in captured operative text.",
  },
  "19-WB-02 - Public Version": {
    "grant": {1}, "deny": {2,3,5},
    # roster {1,2,3,4,5}; 1 awarded, 4 denied already in DB. mixed = 2,3,5. Order grants C1, denies C4 explicitly.
    "quote": "ORDERED that Claimant 1 shall receive an award of 08 percent ... and it is further ORDERED that Claimant 4's whistleblower award claim be, and hereby is, denied",
    "deny_conf": "medium",
    "warning": "Operative ORDER grants C1 and explicitly denies C4 only; C2,C3,C5 are not granted and order is Granted;Denied -> denied. Not individually enumerated for 2,3,5 in captured text.",
  },
  "19-WB-04": {
    "grant": {1}, "deny": {2},
    "quote": "ORDERED that Claimant 1 shall receive % of monetary sanctions collected ... (order Granted; Denied; only C1 granted, roster {1,2})",
    "deny_conf": "medium",
    "warning": "Only C1 granted; C2 not granted in a Granted;Denied 2-claimant order -> denied. Deny clause for C2 not in captured operative text.",
  },
  "19-WB-05": {
    "grant": {1}, "deny": {2,3,4,5},
    "quote": "ORDERED that Claimant 1 shall receive ... of the monetary sanctions collected (order Granted; Denied; only C1 granted, roster {1..5})",
    "deny_conf": "medium",
    "warning": "Only C1 granted; C2-C5 not granted in a Granted;Denied 5-claimant order -> denied. Per-claimant deny clause not in captured operative text.",
  },
  "26-WB-02 Final Order - PUBLIC_Redacted": {
    "grant": {2}, "deny": {3},
    # roster {1,2,3}; C1 already 'denied' in DB. mixed = 2,3. Order grants C2, denies C1. C3 not mentioned.
    "ambiguous": {3},
    "quote": "ORDERED that Claimant 2 shall receive ... It is further ORDERED that Claimant 1's award claims be denied.",
    "warning": "Order grants C2, denies C1 (already denied in DB). Claimant 3 is NOT named in the operative ORDER -> ambiguous (cannot ground its outcome).",
  },
  "Docket No. 3 - 2 Public Version - To Post": {
    "generic": True,
    "quote": "ORDERED that the Applicant shall receive an award of ...% ... and it is further ORDERED that [Redacted] whistleblower award claim be, and hereby is, denied",
    "warning": "DB has ONE generic num=null 'Claimant' row; order grants the Applicant and denies a redacted claim. Single conflated/redacted row cannot carry a clean binary outcome.",
  },
  "Docket No. 4 - 2 Public Version - To Post": {
    "generic": True,
    "quote": "ORDERED that the Applicant shall receive an award of ...% ... and it is further ORDERED that [Redacted] whistleblower award claims be, and hereby are, denied",
    "warning": "DB has ONE generic num=null 'Claimant' row; order grants the Applicant and denies redacted claims. Single conflated/redacted row cannot carry a clean binary outcome.",
  },
  "Docket No. 5 - 2 Public Version - To Post": {
    "generic": True,
    "quote": "ORDERED that the Applicant shall receive an award of ...% ... and it is further ORDERED that [Redacted] whistleblower award claim be, and hereby is, denied",
    "warning": "DB has ONE generic num=null 'Claimant' row; order grants the Applicant and denies a redacted claim. Single conflated/redacted row cannot carry a clean binary outcome.",
  },
  "No. 20-WB-04": {
    "grant": {1,3,4,2}, "deny": set(),
    # order: Claimant 1,3,4 each receive awards, and Claimant 2 receive % -> all 4 granted; C5 already 'denied' in DB. mixed=1,2,3,4 all granted.
    "quote": "ORDERED that Claimant 1, Claimant 3, and Claimant 4 each receive whistleblower awards of *% , and that Claimant 2 receive % , of the monetary sanctions collected",
  },
  "No. 20-WB-05": {
    "grant": {1}, "deny": {2,3,4},
    # roster {1..5}; C5 already 'denied' in DB. mixed = 1,2,3,4. Order grants C1, denies C5 explicitly.
    "quote": "ORDERED that Claimant 1 shall receive of monetary sanctions collected ... It is further ORDERED that Claimant 5's whistleblower award claim be, and hereby is, denied",
    "deny_conf": "medium",
    "warning": "Operative ORDER grants C1 and explicitly denies C5 (already denied in DB); C2,C3,C4 not granted in a Granted;Denied order -> denied. Not individually enumerated for 2,3,4.",
  },
  "No. 20-WB-06": {
    "grant": {1}, "deny": set(),
    # roster {1,2}; C2 already 'denied' in DB. mixed = 1. Order grants C1.
    "quote": "ORDERED that Claimant 1 shall receive an award of percent ...% of the monetary sanctions collected",
  },
  "No. 20-WB-09": {
    "grant": {1}, "deny": {2},
    "quote": "It is hereby ORDERED that Claimant 1 shall receive % of the monetary sanctions ... and it is further ORDERED that the award claim of Claimant 2 [be, and] hereby is, denied",
  },
  "No. 20-WB-10": {
    "grant": {1,4}, "deny": {2,3},
    # roster {1..5}; C1,C4 already 'awarded', C5 already 'denied' in DB. mixed = 2,3. Order grants only C1,C4 -> 2,3 denied.
    "quote": "ORDERED that Claimant 1 shall receive an award of percent and Claimant 4 an award of percent ...% of the monetary sanctions collected",
    "deny_conf": "medium",
    "warning": "Operative ORDER grants only C1 and C4; C2,C3 not granted in a Granted;Denied order -> denied (C5 already denied in DB). Deny clause for 2,3 not enumerated in captured text.",
  },
  "No. 21-WB-02 ": {
    "grant": {1}, "deny": {2,3},
    "quote": "ORDERED that Claimant 1 shall receive of monetary sanctions collected (order Granted; Denied; roster {1,2,3}, only C1 granted)",
    "deny_conf": "medium",
    "warning": "Only C1 granted; C2,C3 not granted in a Granted;Denied 3-claimant order -> denied. Deny clause not enumerated in captured text.",
  },
  "No. 21-WB-07": {
    "grant": {1}, "deny": {2},
    # Claimant 1 awarded (multi-action), State Regulator portion denied. roster {1,2}.
    "quote": "ORDERED that Claimant 1 shall receive an award of the monetary sanctions collected ... in the Covered Action ... related Federal/Foreign Regulator action. Claimant's application for an award for the State Regulator action is denied.",
    "grant_conf": "medium", "deny_conf": "low",
    "warning": "OCR severely garbled; order grants Claimant 1 across several actions and denies the State-Regulator-action portion. The doc reads as a SINGLE claimant (Claimant 1) partly granted/partly denied; DB shows a 2nd row (C2) whose outcome is NOT separately stated. C1->awarded; C2->ambiguous.",
    "ambiguous": {2},
  },
  "No. 22-WB-01": {
    "grant": {1,2}, "deny": {4}, "ambiguous": {3},
    # roster mixed = {1,2,3,4}. Order grants C1,C2 and explicitly denies C4. C3 is NOT named anywhere in the operative ORDER -> ambiguous (don't guess).
    "quote": "ORDERED that Claimant 1 shall receive and Claimant 2 shall receive of monetary sanctions collected ... It is further ORDERED that Claimant 4's award claim shall be, and is, denied",
    "warning": "Operative ORDER grants C1,C2 (high) and explicitly denies C4 (high). Claimant 3 is NOT named in the operative ORDER -> ambiguous (cannot ground its outcome).",
  },
  "No. 22-WB-02": {
    "grant": {1,2}, "deny": set(), "ambiguous": {3,4},
    # roster mixed = {1,2,3,4}. Operative ORDER grants only C1,C2 ("each receive ... for a total of"). C3,C4 NOT named in the operative ORDER -> ambiguous.
    "quote": "ORDERED that Claimant 1 and Claimant 2 shall each receive of the monetary sanctions collected in the Covered Action, for a total of ...",
    "warning": "Operative ORDER grants C1,C2 (high). Claimants 3,4 are NOT named in the operative ORDER (order is Granted;Denied so they are presumably denied, but not stated in the captured disposition) -> ambiguous (cannot ground their outcome).",
  },
  "No. 22-WB-04": {
    "grant": {2,3,4,6}, "deny": {1,5,7,8,9}, "ambiguous": {17},
    # operative ORDER grants 2,3,4,6 and denies 1,5,7,8 (high). C9 denied via CRS determination + withdrawal (medium).
    # C17 appears ONLY in the caption — its outcome is NOT stated in the order/CRS body -> ambiguous (do NOT guess).
    "quote": "ORDERED that Claimant 2, Claimant 3, and Claimant 6 each shall receive an award ... and Claimant 4 receive an award ... and it is further ORDERED that the claims of Claimant 1, Claimant 5, Claimant 7, and Claimant 8 are denied",
    "deny_conf_overrides": {9: ("medium","The CRS also determined to deny the award applications of Claimant 1, Claimant 5, Claimant 7, Claimant 8, and Claimant 9 ... Claimant 9 withdrew claim for award ... after receiving the Preliminary Determination")},
    "warning": "Operative ORDER grants {2,3,4,6}, denies {1,5,7,8} (high). Claimant 9 denied per the CRS determination + withdrawal (medium). Claimant 17 appears ONLY in the caption and its outcome is NOT stated anywhere in the order/CRS body -> ambiguous (validated against the real PDF No._22-WB-04.pdf).",
  },
  "No. 23-WB-04": {
    "grant": {1,2,3}, "deny": {4},
    # roster {1..4}; C1,C2,C3 already 'awarded' in DB. mixed = 4. Order denies C4.
    "quote": "It is further ORDERED that Claimant 4's whistleblower award be, and hereby is, denied",
  },
  "No. 23-WB-05": {
    "grant": {1}, "deny": {2,3,4},
    "quote": "ORDERED that the award amount for Claimant 1 should be ... of the total monetary sanctions collected ... Claimant 1 would receive an award payment of ...",
    "deny_conf": "medium",
    "warning": "Operative ORDER addresses only Claimant 1 (awarded); C2,C3,C4 not granted in a Granted;Denied 4-claimant order -> denied. Their deny clause is not in the captured operative text (likely earlier CRS section).",
  },
  "No. 23-WB-06": {
    "grant": {1}, "deny": {2},
    "quote": "ORDERED that Claimant 1 shall receive of the monetary sanctions collected, or to be collected, in the Covered Action (order Granted; Denied; roster {1,2})",
    "deny_conf": "medium",
    "warning": "Only C1 granted; C2 not granted in a Granted;Denied 2-claimant order -> denied. Deny clause for C2 not in captured operative text.",
  },
  "No. 24-WB-02_0": {
    "grant": {1}, "deny": {2},
    # roster {1,2}; C1 already 'awarded' in DB. mixed = 2. results Granted;Denied -> C2 denied.
    "quote": "a % award would result in a total payment of $ to Claimant 1 ... (Claimant 1 awarded; order Granted; Denied; 2-claimant roster)",
    "deny_conf": "medium",
    "warning": "Claimant 1 awarded; Claimant 2 not granted in a Granted;Denied 2-claimant order -> denied. Explicit C2 deny clause not in captured operative text.",
  },
  "No. 24-WB-03": {
    "grant": {1}, "deny": {2},
    # roster {1,2}; C1 already 'awarded' in DB. mixed = 2. Order denies C2 explicitly.
    "quote": "It is further ORDERED that Claimant 2's whistleblower award be, and hereby is, denied",
  },
  "No. 24-WB-06": {
    "grant": {1}, "deny": {2,3,4,5,6},
    "quote": "ORDERED that the award amounts for Claimant 1 would be ... (only Claimant 1 awarded; order Granted; Denied; roster {1..6})",
    "deny_conf": "medium",
    "warning": "Operative ORDER awards only Claimant 1; C2-C6 not granted in a Granted;Denied order -> denied. Their per-claimant deny clauses are in the earlier CRS section, not the captured operative tail.",
  },
  "No. 24-WB-07": {
    "grant": {1}, "deny": {2,3,4,5,6},
    "quote": "It is hereby ORDERED that Claimant 1 shall receive of the monetary sanctions collected ... All other claims are hereby denied.",
    "deny_conf": "medium",
    "warning": "Operative ORDER grants Claimant 1 and denies via the catch-all 'All other claims are hereby denied' (C2-C6 not individually named in the ORDER clause) -> medium confidence.",
  },
  "No. 24-WB-11": {
    "grant": {1,2}, "deny": {3,4,5,6},
    "quote": "ORDERED that Claimant 1 and Claimant 2 each shall receive an award ... and it is further ORDERED that the claims of Claimant 3, Claimant 4, Claimant 5, and Claimant 6 are denied",
  },
  "No. 25-WB-01": {
    "grant": {1,2}, "deny": {3,4,5},
    # roster {1..5}; C1,C2 already 'awarded' in DB. mixed = 3,4,5. Order denies 3,4,5.
    "quote": "It is finally ORDERED that the claims of Claimant 3, Claimant 4, and Claimant 5 are denied",
  },
  "No.26-WB-01": {
    "grant": {1,6}, "deny": {2,5},
    # roster {1..7}; mixed = all 7. Order grants 1,6; denies 2,5. C3,C4,C7 NOT named -> ambiguous.
    "ambiguous": {3,4,7},
    "quote": "ORDERED that Claimant 1 and Claimant 6 [receive] of the monetary sanctions collected ... and it is further ORDERED that the applications of Claimant 2 and Claimant 5 be, and hereby are, denied",
    "warning": "Operative ORDER grants {1,6}, denies {2,5}. Claimants 3,4,7 are NOT named in the operative ORDER -> ambiguous (cannot ground their outcome from the captured disposition).",
  },
}


def main():
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row; cur = con.cursor()
    cur.execute("SELECT DISTINCT order_source_id FROM cftc_claimants WHERE outcome='mixed' ORDER BY order_source_id")
    oids = [r["order_source_id"] for r in cur.fetchall()]

    missing = [o for o in oids if o not in DISPO]
    if missing:
        raise SystemExit("DISPO missing orders: " + repr(missing))

    rows = []
    audit = []
    for oid in oids:
        d = DISPO[oid]
        cur.execute("""SELECT claimant_id, claimant_label, claimant_number, outcome
                       FROM cftc_claimants WHERE order_source_id=? AND outcome='mixed'
                       ORDER BY claimant_number, claimant_id""", (oid,))
        mixed = [dict(r) for r in cur.fetchall()]
        mixed_nums = [c["claimant_number"] for c in mixed]

        if d.get("generic"):
            for c in mixed:
                rows.append(_row(oid, c, "ambiguous", d["quote"], "low", "generic_single_row",
                                 d.get("warning","")))
            audit.append({"order_source_id": oid, "mode": "generic", "mixed_rows": len(mixed),
                          "resolved": "all ambiguous", "warning": d.get("warning","")})
            continue

        grant = set(d.get("grant", set()))
        deny = set(d.get("deny", set()))
        ambig = set(d.get("ambiguous", set()))
        overrides = d.get("deny_conf_overrides", {})

        # GATE: grant/deny disjoint
        if grant & deny:
            raise SystemExit(f"{oid}: grant&deny overlap {grant & deny}")

        n_award = n_deny = n_amb = 0
        for c in mixed:
            n = c["claimant_number"]
            if n in ambig:
                rows.append(_row(oid, c, "ambiguous", d["quote"], "low", "named_uncovered",
                                 d.get("warning","")))
                n_amb += 1
            elif n in grant:
                rows.append(_row(oid, c, "awarded", d["quote"], d.get("grant_conf","high"),
                                 "operative_grant", d.get("warning","") if d.get("grant_conf") else ""))
                n_award += 1
            elif n in deny:
                conf, q = d.get("deny_conf","high"), d["quote"]
                if n in overrides:
                    conf, q = overrides[n]
                rows.append(_row(oid, c, "denied", q, conf, "operative_deny",
                                 d.get("warning","") if (conf!="high") else ""))
                n_deny += 1
            else:
                # mixed row not covered by grant/deny/ambig -> flag ambiguous, do NOT guess
                rows.append(_row(oid, c, "ambiguous", d["quote"], "low", "uncovered_gate_fail",
                                 f"claimant_number {n} not in grant{sorted(grant)}/deny{sorted(deny)}/ambig{sorted(ambig)}"))
                n_amb += 1

        audit.append({"order_source_id": oid, "mode": "parsed",
                      "mixed_nums": mixed_nums, "grant": sorted(grant), "deny": sorted(deny),
                      "ambiguous": sorted(ambig),
                      "resolved_award": n_award, "resolved_deny": n_deny, "resolved_ambig": n_amb,
                      "warning": d.get("warning","")})

    con.close()

    # write outputs
    with open(os.path.join(OUTBASE,"cftc_mixed_resolved.jsonl"),"w",encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False)+"\n")
    cols=["order_source_id","claimant_id","claimant_label","claimant_number","prior_outcome",
          "resolved_outcome","evidence_quote","confidence","method","parse_warning"]
    with open(os.path.join(OUTBASE,"cftc_mixed_resolved.csv"),"w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows: w.writerow(r)
    with open(os.path.join(OUTBASE,"_audit.json"),"w",encoding="utf-8") as f:
        json.dump(audit, f, indent=1, ensure_ascii=False)

    from collections import Counter
    c = Counter(r["resolved_outcome"] for r in rows)
    cc = Counter(r["confidence"] for r in rows)
    summary = {
        "n_orders": len(oids),
        "n_mixed_rows": len(rows),
        "resolved_counts": dict(c),
        "confidence_counts": dict(cc),
        "ambiguous_rows": [(r["order_source_id"], r["claimant_label"]) for r in rows if r["resolved_outcome"]=="ambiguous"],
    }
    with open(os.path.join(OUTBASE,"_resolve_summary.json"),"w",encoding="utf-8") as f:
        json.dump(summary, f, indent=1, ensure_ascii=False)
    with open(os.path.join(OUTBASE,"_resolve_summary.txt"),"w",encoding="utf-8") as f:
        f.write(f"n_orders={summary['n_orders']} n_mixed_rows={summary['n_mixed_rows']}\n")
        f.write(f"resolved_counts={summary['resolved_counts']}\n")
        f.write(f"confidence_counts={summary['confidence_counts']}\n")
        f.write(f"n_ambiguous={len(summary['ambiguous_rows'])}\n")
        for oid,lab in summary["ambiguous_rows"]:
            f.write(f"  AMBIG: {oid} :: {lab}\n")
    print("rows:", len(rows), "counts:", dict(c))


def _row(oid, c, outcome, quote, conf, method, warning):
    return {
        "order_source_id": oid,
        "claimant_id": c["claimant_id"],
        "claimant_label": c["claimant_label"],
        "claimant_number": c["claimant_number"],
        "prior_outcome": c["outcome"],
        "resolved_outcome": outcome,
        "evidence_quote": quote,
        "confidence": conf,
        "method": method,
        "parse_warning": warning,
    }


if __name__ == "__main__":
    main()
