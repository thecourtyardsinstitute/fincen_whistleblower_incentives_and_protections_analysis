# Thread: Make aggregation of related sub-$1M actions mandatory ("will/shall"), not discretionary ("may")

> Comment thread. NPRM-design + comparator argument. Anchored to VERIFIED `context/src/nprm_section_index.md` (lines 52, 63, 64, 169, 205) + NPRM PDF p.86–87, p.47. SEC comparator verified verbatim against primary CFR (Cornell LII 17 CFR 240.21F-4).

## Problem
- **NPRM provision:** `31 CFR 1010.930(a)(3)(iii)` (NPRM PDF p.87; 91 FR 16328); RFC #2 (§IV, PDF p.47).
- **Quoted design at issue (verbatim, PDF p.87):** *"(iii) FinCEN **MAY** treat as a single covered action any two or more judicial or administrative actions that (A) arise out of substantially the same facts, (B) are successfully enforced at substantially the same time, and (C) may individually result in monetary sanctions less than $1,000,000 each, but which collectively result in monetary sanctions exceeding $1,000,000."*
- **What it proposes / the design choice:** Aggregation of related sub-$1M actions into one "covered action" is **discretionary** ("FinCEN may," not by rule) and gated by a **conjunctive** test. The two genuinely restrictive conjuncts are **(A) substantially the same facts AND (B) successfully enforced at substantially the same time**; conjunct **(C)** is a *descriptive carve-out* identifying the sub-$1M population eligible for aggregation, not an extra hurdle (precision per adversarial review). The $1,000,000 covered-action threshold (a)(3), PDF p.86) is statutory (31 U.S.C. 5323(a)(1)) and flat/un-indexed.
- **Why it is contestable:** SEC aggregates the same fact pattern **by rule** (mandatory "will," single same-nucleus test) under 17 CFR 240.21F-4(d)(1)–(2). FinCEN's discretionary "may" + the whistleblower-uncontrollable "same time" prong means identical underlying conduct that fragments into several sub-$1M resolutions can yield a covered action (and award) at SEC but **no covered action at FinCEN**. RFC #2 (PDF p.47) expressly invites comment on whether "same time"/factors should govern aggregation — this comment is directly responsive.

## Why it harms (the mechanism)
- **Who is harmed / which program objective:** Whistleblowers with meritorious tips on coordinated AML/sanctions schemes that Treasury/DOJ resolve as several smaller actions; and the program objective of incentivizing tips precisely where AML enforcement is most fragmented.
- **How the design produces the harm:** Such a whistleblower has **no right** to aggregation — it occurs only if FinCEN affirmatively elects to aggregate *and* conjuncts (A)+(B) are met. The most damaging conjunct is (B), "successfully enforced at substantially the same time," a condition driven by prosecutorial sequencing and **entirely outside the whistleblower's control**. The rule's own text (prong C) concedes constituent actions "may individually result in monetary sanctions less than $1,000,000 each" — i.e., the predicate sub-$1M fact pattern is contemplated and foreseeably common.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| FinCEN "may" + conjunctive gate | NPRM PDF p.86–87; `nprm_section_index.md` lines 52, 63, 169, 205 | verbatim, primary-sourced |
| SEC by-rule "will treat" + "will deem" | 17 CFR 240.21F-4(d)(1)–(2) via Cornell LII | verbatim, primary CFR |
| SEC sanction sizes (to size sub-$1M tail) | `02build/wb.db` `sec_orders.total_sanctions_collected` | **0/1011 populated — cannot size** |
| CFTC sanction sizes | `02build/wb.db` `cftc_orders.sanctions_collected` | **2/148 populated — still cannot size; both populated values are sub-$1M ($290K, $240K)** |
| Implied-sanction back-out | `sec_claimants.award_dollar ÷ award_pct` (non-redacted, outcome=awarded) | only **n=2**, both >$1M ($2.0M, $3.3M) — uninformative on sub-$1M tail |
| Multi-action prevalence (descriptive) | `sec_orders.covered_action_count`, `has_related_action` | 484/1011 (47.9%) have count>1; 375/1011 (37.1%) related-action=1 — sizes HOW OFTEN aggregation occurs, NOT component sizes |
| IRS aggregate proceeds | `irs_annual_stats` FY2015–2024 | aggregate only, no per-action sizes |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **SEC does it by rule:** 17 CFR 240.21F-4(d)(1) — *"the Commission **will treat** as a Commission action two or more administrative or judicial proceedings brought by the Commission if these proceedings arise out of the same nucleus of operative facts"* (mandatory verb, **single-prong** test, no "same time" requirement). And (d)(2): *"the Commission **will deem** as part of the Commission action … any subsequent Commission proceeding that, individually, results in a monetary sanction of $1,000,000 or less, and that arises out of the same nucleus of operative facts."*
- **The outcome that resulted:** SEC adopted by-rule aggregation in 2011 (Release 34-64545) so smaller related actions combine into one compensable action — expanding award availability.
- **So FinCEN's choice implies:** A discretionary "may" + WB-uncontrollable "same time" prong narrows effective coverage of fragmented AML enforcement relative to SEC.

## Analysis plan (what scripts in src/ will do)
- Read-only DB queries (no `src/` script committed this pass — queries are one-liners, results captured in `data/stats.json`): confirm sanction-size columns 0/1011 (SEC) and only 2/148 populated (CFTC, both sub-$1M); the n=2 implied-sanction back-out; and multi-action prevalence (count>1 = 484/1011; related-action=1 = 375/1011).
- No LLM augmentation needed — this is a textual/legal design-contrast argument.

## The fix (specific, superior, evidenced)
1. **Replace "may treat" with "will/shall treat"** in (a)(3)(iii), mirroring SEC's mandatory verb — converting a discretionary grace into a whistleblower right.
2. **Drop the WB-uncontrollable conjunct (B)** ("successfully enforced at substantially the same time") in favor of SEC's single same-nucleus test; where FinCEN keeps a timing factor, **define a 12-month bright line** (responsive to RFC #2) rather than case-by-case discretion.
3. **Adopt SEC's deeming rule** (21F-4(d)(2)): expressly count subsequent same-facts proceedings that individually result in ≤$1,000,000 toward/within the covered action.
4. **Consider indexing the $1M threshold** (secondary ask — the statutory floor cannot be changed by rule, but FinCEN can address erosion).

## Headline numbers (verified)
| Metric | Value | Source (verified) |
|---|---|---|
| FinCEN aggregation verb | "may" (discretionary) | NPRM PDF p.87 |
| SEC aggregation verb | "will" (mandatory), single same-nucleus prong | 17 CFR 240.21F-4(d)(1), Cornell LII |
| SEC sub-$1M deeming | "will deem … ≤$1,000,000 … same nucleus" | 17 CFR 240.21F-4(d)(2), Cornell LII |
| SEC sanction-size DB coverage | 0/1011 | `wb.db sec_orders.total_sanctions_collected` |
| CFTC sanction-size DB coverage | 2/148 (both sub-$1M: $290K, $240K) | `wb.db cftc_orders.sanctions_collected` |
| Implied-sanction back-out | n=2 (both >$1M: $2.0M, $3.3M) | `wb.db sec_claimants` |
| SEC multi-action prevalence | 484/1011 (47.9%) count>1; 375/1011 (37.1%) related-action | `wb.db sec_orders` |

## Open questions / follow-on threads
- `fincen_data_request_action_sizes`: §VI "better baseline data" ask — FinCEN should publish the distribution of BSA/IEEPA/TWEA/Kingpin action sizes (the data FinCEN holds and we cannot derive).
- `fincen_threshold_indexing`: standalone comment on the flat, un-indexed $1M threshold (31 U.S.C. 5323(a)(1)) — erosion over time.
- `fincen_conjunctive_timing_prong`: deeper dive on prong (B) "substantially the same time" as a prosecution-sequencing-driven, WB-uncontrollable gate.

## STATUS
**FILING COPY DONE (2026-06-01): `02_aggregation_comment_FILING.md`.** Verification pass 2026-06-01: SEC 21F-4(d)(1)-(2) re-confirmed verbatim (Cornell LII + eCFR); DB numbers reproduced byte-for-byte from frozen wb.db (sanctions 0/1011 SEC, 2/148 CFTC both sub-$1M, multi-action 484/1011=47.9% + 375/1011=37.1%). Filing asserts NO "% of BSA actions <$1M" number (none verified); rests on the textual design contrast + FinCEN's in-rule (C) concession + a data-request ask.
>
> **Caveats.** (C) is a descriptive carve-out, not a third hurdle → frame as a "two-part restrictive gate"; the DB can show multi-action prevalence (~48%) but cannot size the sub-$1M tail. No verified FinCEN preamble "many BSA actions <$1M" statistic exists (only the codified (C) acknowledgment + a conditional preamble restatement at p.16332–33); descriptive, not causal, throughout. SEC 21F-4(d) text confirmed verbatim; the "many BSA <$1M" figure is a data-request ask, never a stated number.
