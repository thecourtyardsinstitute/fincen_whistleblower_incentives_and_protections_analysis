# Thread: FinCEN's undefined "reasonable time," unappealable award amount, and missing statement-of-reasons reproduce the IRS §7623 program's reviewability-litigation pathology

> Anchored to `context/src/nprm_section_index.md` (NPRM PDF 91 FR 16328).
> The core descriptive finding is about reachability/gatekeeping litigation dominating the IRS §7623 record. The SEC amount-reviewability comparator is false on verbatim text and is not used; the §6103 point is framed as disclosure to the reviewing tribunal, not to the claimant. The n=46 category counts reproduce from `context/threads/_augmentation/irs_legal_issue/extractions.jsonl`; the Myers §6103 letter quote, the 972-17W in-camera holding, and Myers 30-day-non-jurisdictional (928 F.3d 1025) are all primary-verified. Filing copy = `02_gatekeeping_comment_FILING.md`.

## Problem
- **NPRM provisions (two, read together):**
  - `31 CFR 1010.930(b)(2)` (NPRM PDF p.89; disc. p.8–14) — where a WB reported elsewhere first, the WB must "also" give the information to FinCEN within a **"reasonable time."** The term is **undefined in the rule**; FinCEN defers it to "separate guidance." **§IV RFC #3 (PDF p.47)** expressly asks whether it should be "a specific number of days" — the rule should define it rather than deferring it to later guidance.
  - `31 CFR 1010.930(g)` (PDF p.102–103; disc. p.44–46) — (g)(1) makes "whether/to-whom/amount" FinCEN's discretion; a final determination may be appealed to a Court of Appeals within 30 days **EXCEPT the award AMOUNT (unappealable).** (g)(3) **excludes from the reviewable administrative record** pre-decisional/deliberative, classified, law-enforcement-sensitive, BSA-reported, privileged materials, other claimants' materials, and **documents held only by other agencies (e.g., OFAC).** The NPRM contains **no statement-of-reasons commitment** for denials, and `(d)(1)` puts "complete responsibility to monitor" for a Notice of Covered Action (NoCA) on the WB.
- **The design choice:** an unreasoned denial + an undefined/tight clock + a record that excludes the deliberative/agency-held basis.
- **Why it is contestable:** a WB cannot know *why* a tip failed or *when* a follow-on filing is due, so review is lost on procedure before any merits question is reached. There is **no enumerated RFC** for a no-NoCA contest mechanism; raise that under §IV #11 ("organization clear enough … without expert advice") + the catch-all.

## Why it harms (the mechanism)
- **Who is harmed / objective:** the WB (esp. pro se / low-income) and the program's tip-incentive credibility. The agency's confidentiality interest (protecting reported-entity/SAR data) gets conflated with withholding *its own reasoning* from the claimant and the reviewing court — a program-design choice, not a statutory necessity.
- **Causal mechanism:** unreasoned denial → claimant cannot evaluate or properly time a challenge → undefined/short clock + record excluding the deliberative basis → review lost on procedure → reviewability litigation displaces merits. The mature IRS §7623 program is the cautionary comparator for exactly this design.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| IRS legal-issue categories + outcome + cites_6103 | `context/threads/_augmentation/irs_legal_issue/extractions.jsonl` (n=46) + `.csv` | litigated/reported-opinion subset only; descriptive, not causal |
| §6103-driven opaque denial letter | Myers 148 T.C. No. 20 (docket 2181-15W); 22231-12W; 972-17W | quotes verified against the opinions; Myers letter-quote confirmed vs 148 T.C. No. 20 |
| FinCEN provisions | `context/src/nprm_section_index.md` | (b)(2)+RFC#3; (g)(1)/(g)(3); (d)(1); (e)(4) |
| SEC comparator | `context/schema/sec.md` | vs SEC Rule 21F-10(d)/21F-13 |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **IRS does it this way:** §6103-driven opaque denial letters ("cannot share our analysis with you because of … section 6103") + a threshold "the Secretary proceeded against a taxpayer" jurisdictional gate (§7623(b)(1)).
- **The outcome that resulted:** **50% (23/46)** of reported §7623 WB opinions litigate reachability/gatekeeping mechanics, **35% (16/46)** on the clean jurisdiction+timeliness core; even "wins" (21 procedural / 20 denied) mostly just earn the right to be heard; Myers spent ~16 years (2009 application → 2025 dismissal) litigating reviewability, not award size.
- **So FinCEN's choice implies:** undefined re-filing clock + unappealable amount + no statement-of-reasons + record excluding deliberative/agency-held basis → it imports the same reviewability morass.

## Analysis (what scripts in src/ do)
- `src/recompute_gatekeeping_share.py` → reads the IRS legal-issue extractions JSONL (read-only), recomputes the category distribution, the 3-cat / broad cuts, outcomes, and the §6103 docket set → writes `data/stats.json`. No SQL; the frozen wb.db is not needed for this thread.

## Derived data
- Uses `context/threads/_augmentation/irs_legal_issue/extractions.jsonl` (legal_issue_category + outcome_for_whistleblower + cites_6103).

## The fix (specific, superior, evidenced)
- **(a) Statement of reasons:** require a brief, WB-specific written basis for every denial / non-NoCA decision in §1010.930(e)(4). Confidentiality protects reported-entity identity, not the agency's reasoning to the claimant.
- **(b) Define "reasonable time" in (b)(2)** as a concrete number of days in the rule itself (RFC #3) — not deferred guidance.
- **(c) No-NoCA contest path** for declined-to-post NoCAs, so upstream discretion is not unreviewable (§IV #11 + catch-all).
- **Floor from the strongest confidentiality statute:** even §6103 does NOT bar disclosing the record to the reviewing tribunal — 972-17W holds §6103(h)(4)(A) authorizes in-camera disclosure to the Court. FinCEN (Title 31/50 program, BSA/IEEPA/TWEA/Kingpin) has **no §6103 at all** and so cannot even invoke a taxpayer-privacy excuse — it should do better, not worse.

## Headline numbers
| Metric | Value | Source (verified) |
|---|---|---|
| Gatekeeping/reachability+anonymity share (3-cat) | 23/46 = 50.0% | extractions.jsonl (jurisdiction 11 + timeliness 5 + anonymity 7) |
| Clean jurisdiction+timeliness core | 16/46 = 34.8% | extractions.jsonl |
| Broad reviewability cut (7-cat) | 33/46 = 71.7% | extractions.jsonl (+scope 5, mand/disc 2, SJ 2, CDP 1) |
| Award-merits residue | 11/46 = 23.9% | collected_proceeds 8 + abuse_of_discretion_merits 3 |
| Opinions citing §6103 | 10/46 | extractions.jsonl cites_6103=True |
| Outcomes | 21 procedural_win / 20 denied / 3 mixed / 2 remanded | wb.db irs_opinions.outcome (canonical) |

## Notes and caveats
- The Myers WBO-letter §6103 quote is confirmed vs 148 T.C. No. 20 (presented as the WBO letter's stated rationale). 972-17W in-camera holding + Myers 928 F.3d 1025 (30-day non-jurisdictional) are also primary-verified. The 2025 Myers final disposition is confirmed to June 2025 only — cite conservatively.
- SEC comparator: do **NOT** use amount-reviewability — it is false on verbatim text (15 U.S.C. 78u-6(f) ≡ FinCEN (g)(1)). The filing omits any SEC amount-reviewability contrast.
