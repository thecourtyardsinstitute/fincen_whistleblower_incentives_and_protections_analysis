"""
Separate the 90-day AWARD-APPLICATION deadline (the 1010.930(d)(1) analog) from
the other grounds that the frozen schema lumps into denial_category='untimely'.

WHY: 00_problem.md / 02_..._FILING.md lean on "70 of 798 SEC denials are coded
'untimely' -> the realized cost of a 90-day-clock regime." But denial_category
does NOT distinguish the 90-day Form WB-APP filing clock (Rule 21F-10(b)) from
unrelated grounds the coder also tagged 'untimely'. Reading all 70 denial_reason_text
blobs shows the bucket is mixed: most are the 90-day clock, but a large minority
are pure no-causation ("did not lead to successful enforcement") denials, plus a
few form/manner (21F-9/21F-2) and the Dodd-Frank pre-2010 effective-date bar.

This is the thread-scoped LLM-extraction step the threads README sanctions: the
adjudicated label per claimant (read from the order text by an LLM)
is stored as JSONL in ../data/. A deterministic keyword pass runs alongside as an
auditable cross-check and the script reports agreement.

READ-ONLY over frozen wb.db. Outputs -> ../data/untimely_ground_classification.jsonl
and ../data/untimely_ground_summary.json. Nothing in the core schema is touched.

LIMITATION: denial_reason_text is captured at <=1500 chars, so a ground stated
later in a long order may be absent from the text. Therefore:
  * the 90-day count (40) is a defensible FLOOR for "the clock is an operative
    ground in this order";
  * 'no_nexus_only' means "no 90-day ground visible in the captured text", not a
    proven mis-code of the underlying order.
"""
import sqlite3, json, re
from pathlib import Path

DB = Path(__file__).resolve().parents[4] / "02build" / "wb.db"
OUT_JSONL = Path(__file__).resolve().parents[1] / "data" / "untimely_ground_classification.jsonl"
OUT_SUMMARY = Path(__file__).resolve().parents[1] / "data" / "untimely_ground_summary.json"

# ---------------------------------------------------------------------------
# Adjudicated labels: claimant_id -> (ground, ninety_day_operative, sub, note)
# Read from each order's denial_reason_text (full 70, 2026-06-01).
#   ground: ninetyday_deadline | no_nexus_only | form_manner_not_wb | pre_2010_bar | unclear
#   ninety_day_operative: True iff the 90-day WB-APP filing clock (21F-10(b)) is
#                         an explicitly stated denial ground in the captured text.
#   sub (for ninetyday_deadline only): 'sole_or_primary' (no nexus ground stated)
#                                      | 'with_nexus' (denied on both grounds)
# ---------------------------------------------------------------------------
ADJ = {
    # --- 90-day deadline, stated alongside a no-causation ground (both grounds) ---
    1980: ("ninetyday_deadline", True, "with_nexus", "nexus + 'received >3 months after the deadline'; cites 21F-8(a)"),
    1998: ("ninetyday_deadline", True, "with_nexus", "nexus + 'untimely award application...within ninety (90) days' 21F-10"),
    2026: ("ninetyday_deadline", True, "with_nexus", "staff didn't receive info + 'submitted an untimely whistleblower award application'"),
    2110: ("ninetyday_deadline", True, "with_nexus", "nexus + 'second basis...failed to meet the deadline'"),
    2111: ("ninetyday_deadline", True, "with_nexus", "nexus + 'untimely award application...within ninety (90) days'"),
    2227: ("ninetyday_deadline", True, "with_nexus", "nexus + 'more than 54 days after the deadline' 21F-10(b)"),
    2238: ("ninetyday_deadline", True, "with_nexus", "nexus + 'application submitted several years after the filing deadline'"),
    2249: ("ninetyday_deadline", True, "with_nexus", "nexus + 'Claimants 1 and 3 submitted untimely award applications...90 days'"),
    2256: ("ninetyday_deadline", True, "with_nexus", "nexus + 'application submitted approximately five months after the deadline'"),
    2267: ("ninetyday_deadline", True, "with_nexus", "nexus + 'separate ground...within 90 days...more than two weeks after the deadline'"),
    2438: ("ninetyday_deadline", True, "with_nexus", "nexus + 'WB-APP signed ~seven months after the deadline' 21F-10(b)"),
    2521: ("ninetyday_deadline", True, "with_nexus", "nexus + 'submitted untimely award applications...within ninety (90) days'"),
    2582: ("ninetyday_deadline", True, "with_nexus", "nexus + not-WB(21F-9a) + 'failed to submit...within ninety (90) days'"),
    2639: ("ninetyday_deadline", True, "with_nexus", "nexus + 'submitted an untimely award application...within ninety (90) days'"),
    2691: ("ninetyday_deadline", True, "with_nexus", "nexus + 'Claimant submitted an untimely award application because...failed'"),
    2743: ("ninetyday_deadline", True, "with_nexus", "nexus + voluntary + 'failed to submit...within ninety (90) days'"),
    2820: ("ninetyday_deadline", True, "with_nexus", "nexus + 'time-barred under Rule 21F-10...more than five months after the deadline'"),
    # --- 90-day deadline as the sole/primary stated ground (incl. waiver doctrine) ---
    1985: ("ninetyday_deadline", True, "sole_or_primary", "'did not submit Form WB-APP within 90 days of posting of NoCA' + 36(a) waiver denied"),
    2004: ("ninetyday_deadline", True, "sole_or_primary", "'no duty to provide direct notice of the filing deadline'"),
    2065: ("ninetyday_deadline", True, "sole_or_primary", "'within 90 days...more than five months after the deadline'; 21F-8(a)"),
    2163: ("ninetyday_deadline", True, "sole_or_primary", "'untimely award application...within ninety (90) days' 21F-10"),
    2252: ("ninetyday_deadline", True, "sole_or_primary", "'within ninety (90) days...more than thirteen years after the deadline'"),
    2265: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'beyond control' declined; 21F-8(a); 11 months after deadline"),
    2284: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'did not file by the deadline...waive pursuant to 21F-8(a)'; unaware NoCA posted"),
    2326: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'failure to timely file beyond claimant's control'; 21F-8(a)"),
    2373: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'lack of awareness of NoCA/90-day deadline not extraordinary'; monitor-web-page duty"),
    2394: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'late-filing...beyond control' 21F-8(a)"),
    2439: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'delayed filing of whistleblower application'; email-subscription failure 'under control'"),
    2468: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'years of delay between application deadline and untimely application'; no notice duty"),
    2501: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'file within ninety days...21F-8(a) may waive...extraordinary circumstances'"),
    2687: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'untimely submission under 21F-8(a)'; PennMont cited for the waiver standard"),
    2707: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 21F-10(a)/(b) 90-day quoted; Cerny; 'failure to timely file beyond control'"),
    2828: ("ninetyday_deadline", True, "sole_or_primary", "'untimely, as submitted after the 90-day deadline' 21F-10(b)"),
    2882: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'years of delay'; 'constructive, not actual, notice'"),
    2944: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'filed after the deadline...waive...extraordinary circumstances'; hackers argument"),
    3074: ("ninetyday_deadline", True, "sole_or_primary", "WAIVER: 'late-filed WB-APPs'; 21F-10(a) 90-day bar; unaware of program"),
    3078: ("ninetyday_deadline", True, "sole_or_primary", "21F-10(b) WB-APP 90-day text quoted; 'untimely claim...denied'"),
    3110: ("ninetyday_deadline", True, "sole_or_primary", "21F-10(b) WB-APP 90-day text quoted; 'untimely claim...denied'"),
    3111: ("ninetyday_deadline", True, "sole_or_primary", "21F-10(b) WB-APP 90-day text quoted; 'untimely claim...denied'"),
    3112: ("ninetyday_deadline", True, "sole_or_primary", "21F-10(b) WB-APP 90-day text quoted; 'untimely claim...denied'"),
    # --- no-causation only: no 90-day ground in captured text (apparent mis-label) ---
    1991: ("no_nexus_only", False, None, "'did not provide information that led to...'; response re informational trigger"),
    1999: ("no_nexus_only", False, None, "nexus; 'submitted info nearly a year after the Commission instituted the Covered Action' (tip timing, not WB-APP)"),
    2009: ("no_nexus_only", False, None, "'none of Claimants' information was used' nexus"),
    2038: ("no_nexus_only", False, None, "nexus; investigation opened on another individual's info"),
    2061: ("no_nexus_only", False, None, "nexus + 21F-9 form/manner (failed to submit any tip); NOT 21F-10 deadline"),
    2083: ("no_nexus_only", False, None, "REPORTING-DELAY flavor: 120-day internal-report lookback 21F-4(b)(7) + nexus; NOT the 90-day WB-APP clock"),
    2121: ("no_nexus_only", False, None, "nexus; staff did not receive/review info"),
    2184: ("no_nexus_only", False, None, "nexus; not opened on claimant's info"),
    2197: ("no_nexus_only", False, None, "nexus; exam findings not referred to Enforcement"),
    2323: ("no_nexus_only", False, None, "nexus; 'did not lead to successful enforcement'; 21F-4(c)(3)"),
    2369: ("no_nexus_only", False, None, "nexus; investigation opened on OCIE referral, not claimant"),
    2419: ("no_nexus_only", False, None, "nexus; 'did not...led to the successful enforcement'"),
    2511: ("no_nexus_only", False, None, "nexus boilerplate; no 90-day phrase in captured text"),
    2536: ("no_nexus_only", False, None, "nexus; TCRs received after Investigation substantially complete (tip timing)"),
    2708: ("no_nexus_only", False, None, "nexus; 'did not lead to a successful enforcement action'"),
    2737: ("no_nexus_only", False, None, "nexus + not-WB(21F-2a1); no 90-day phrase"),
    2999: ("no_nexus_only", False, None, "nexus ('did not cause the Commission to open its investigation') + confidentiality-agreement procedure"),
    3080: ("no_nexus_only", False, None, "nexus ('did not lead to successful enforcement') + retroactivity footnote (21F-4(b)(1)(iv))"),
    3113: ("no_nexus_only", False, None, "nexus + constitutional objections rejected"),
    3119: ("no_nexus_only", False, None, "nexus; events 1982-1990, previously provided (old-information flavor, framed as causation)"),
    3123: ("no_nexus_only", False, None, "nexus; single tip three years after investigation opened"),
    3146: ("no_nexus_only", False, None, "nexus; opened on a source other than Claimants"),
    3147: ("no_nexus_only", False, None, "nexus; opened on a source other than Claimants (companion to 3146)"),
    # --- not-a-whistleblower / form-and-manner: 21F-9/21F-2, NOT the 90-day clock ---
    2349: ("form_manner_not_wb", False, None, "'did not provide information directly to the Commission via a TCR' 21F-2(a)(1)"),
    2388: ("form_manner_not_wb", False, None, "'not a whistleblower under 21F-2(a)(1)...form/manner required by 21F-9(a)'"),
    3031: ("form_manner_not_wb", False, None, "'failed to submit info in form/manner required under 21F-2(a)(2),8(a),9(a)&(b)'; 90-day rule only quoted as context"),
    # --- Dodd-Frank pre-2010 effective-date bar (distinct temporal-eligibility ground) ---
    3082: ("pre_2010_bar", False, None, "'did not provide information for the first time to the Commission after July 21, 2010'"),
    3083: ("pre_2010_bar", False, None, "'did not provide information for the first time to the Commission after July 21, 2010' (companion to 3082)"),
    # --- unclear / text too thin to assign ---
    2005: ("unclear", False, None, "'application...denied' + related-action only; no nexus or 90-day phrase in captured text"),
    3037: ("unclear", False, None, "'untimely' + PennMont cite only; cannot tell 90-day clock vs pre-2010 bar from text"),
}

# Deterministic keyword cross-check (independent of the adjudication above).
RE_90DAY = re.compile(
    r"ninety \(90\)|within 90 days|90-day|90 day deadline|filing deadline|"
    r"after the deadline|untimely award application|untimely whistleblower award|"
    r"late-?filed|late filing|time-?barred under rule 21f-10|failure to timely file|"
    r"excuse an untimely filing|by the deadline|21f-10\(a\)|21f-10\(b\)|wb-?app within",
    re.I)
RE_PRE2010 = re.compile(r"first time to the commission after july 21, 2010|enactment of the dodd-frank", re.I)
RE_NEXUS = re.compile(
    r"led to the successful enforcement|did not provide information that led|"
    r"commence an examination|open or reopen an investigation|significantly contribute",
    re.I)

def main():
    db = sqlite3.connect(DB)
    rows = list(db.execute(
        "SELECT claimant_id, outcome, denial_reason_text "
        "FROM sec_claimants WHERE denial_category='untimely' ORDER BY claimant_id"))

    recs, agree = [], 0
    for cid, outcome, text in rows:
        t = re.sub(r"\s+", " ", text or "").strip()
        ground, op, sub, note = ADJ.get(cid, ("UNLABELED", None, None, "not in adjudication table"))
        kw_90 = bool(RE_90DAY.search(t))
        kw_pre = bool(RE_PRE2010.search(t))
        kw_nexus = bool(RE_NEXUS.search(t))
        if kw_90 == bool(op):
            agree += 1
        recs.append({
            "claimant_id": cid, "outcome": outcome,
            "ground": ground, "ninety_day_operative": op, "sub": sub,
            "note": note,
            "keyword_signals": {"has_90day": kw_90, "has_pre2010": kw_pre, "has_nexus": kw_nexus},
            "kw_matches_adjudication": kw_90 == bool(op),
        })

    OUT_JSONL.parent.mkdir(exist_ok=True)
    with OUT_JSONL.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    from collections import Counter
    by_ground = Counter(r["ground"] for r in recs)
    by_sub = Counter(r["sub"] for r in recs if r["ground"] == "ninetyday_deadline")
    n90 = sum(1 for r in recs if r["ninety_day_operative"])
    total_denied = db.execute("SELECT COUNT(*) FROM sec_claimants WHERE outcome='denied'").fetchone()[0]

    summary = {
        "n_untimely_coded": len(recs),
        "n_total_sec_denied": total_denied,
        "by_ground": dict(by_ground),
        "ninetyday_subsplit": dict(by_sub),
        "ninety_day_operative_count": n90,
        "share_of_all_denials_untimely_label": round(len(recs) / total_denied, 4),
        "share_of_all_denials_true_90day": round(n90 / total_denied, 4),
        "keyword_crosscheck_agreement": f"{agree}/{len(recs)}",
        "_headline_correction": (
            f"The 90-day award-application clock (21F-10(b), the 1010.930(d)(1) analog) is an "
            f"operative denial ground in {n90} of {len(recs)} 'untimely'-coded SEC denials, "
            f"NOT all 70. Of the {n90}: {by_sub.get('sole_or_primary',0)} state the deadline as the "
            f"sole/primary ground, {by_sub.get('with_nexus',0)} pair it with a no-causation ground. "
            f"The other {len(recs)-n90}: {by_ground.get('no_nexus_only',0)} no-causation only, "
            f"{by_ground.get('form_manner_not_wb',0)} not-a-whistleblower/form-manner, "
            f"{by_ground.get('pre_2010_bar',0)} Dodd-Frank pre-2010 bar, "
            f"{by_ground.get('unclear',0)} unclear."),
        "_limitation": (
            "denial_reason_text capped at 1500 chars; 'no_nexus_only' = no 90-day ground in the "
            "CAPTURED text, not a proven mis-code of the full order. The 90-day count is a floor."),
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
