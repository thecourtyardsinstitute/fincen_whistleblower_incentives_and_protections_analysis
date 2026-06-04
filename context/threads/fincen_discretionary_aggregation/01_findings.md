# Findings — Make aggregation of related sub-$1M actions mandatory (31 CFR 1010.930(a)(3)(iii); RFC #2)

**Headline:** FinCEN's discretionary ("may") aggregation of sub-$1M actions denies whistleblowers a right SEC grants by rule — make it mandatory ("will/shall") on a same-nucleus test, mirroring 17 CFR 240.21F-4(d).

---

## Comment

### (1) The specific NPRM problem
Proposed 31 CFR 1010.930(a)(3)(iii) provides that *"FinCEN **may** treat as a single covered action any two or more judicial or administrative actions that (A) arise out of substantially the same facts, (B) are successfully enforced at substantially the same time, and (C) may individually result in monetary sanctions less than $1,000,000 each, but which collectively result in monetary sanctions exceeding $1,000,000"* (NPRM PDF p.87; codified text, 91 FR 16328). Two design features are load-bearing: aggregation is **discretionary** ("may," not by rule), and it is gated by a **conjunctive** test. Precisely read, the test has **two restrictive conjuncts — (A) substantially the same facts AND (B) successfully enforced at substantially the same time** — while (C) is a *descriptive carve-out* that merely identifies the sub-$1M population eligible for aggregation (FinCEN's own concession that sub-$1M actions exist), not a third hurdle. The base $1,000,000 covered-action threshold ((a)(3), PDF p.86) is statutory (31 U.S.C. 5323(a)(1)) and flat/un-indexed. §IV RFC #2 (PDF p.47) expressly invites comment on whether "substantially the same time"/other factors should govern aggregation — this comment is directly responsive.

### (2) The harm mechanism
A whistleblower with a meritorious tip on a coordinated AML/sanctions scheme that Treasury/DOJ resolve as several sub-$1M actions has **no right** to aggregation: it occurs only if FinCEN affirmatively elects to aggregate *and* conjuncts (A)+(B) are met. The most damaging conjunct is (B) — "successfully enforced at substantially the same time" — a condition entirely outside the whistleblower's control and driven by prosecutorial sequencing. The rule itself concedes the predicate fact pattern exists: prong (C) is FinCEN's own acknowledgment, in the codified text, that constituent actions "may individually result in monetary sanctions less than $1,000,000 each." So identical underlying conduct that fragments into several sub-$1M resolutions can yield **a covered action (and an award) at SEC but no covered action at FinCEN** — narrowing effective coverage precisely where AML enforcement is most fragmented.

### (3) Data + evidence (honest denominators — descriptive, and partly a capability-gap report)
- **The contrast is textual/legal, primary-sourced, and clean.** FinCEN's "may" + 2-part restrictive gate (NPRM PDF p.86–87, verified against `nprm_section_index.md` lines 52, 63, 169, 205) versus SEC's mandatory rule below.
- **Aggregation is COMMON at SEC (positive descriptive evidence).** In the frozen DB, `covered_action_count > 1` for **484/1011 (47.9%)** of orders and `has_related_action = 1` for **375/1011 (37.1%)**. This sizes how *often* multi-action enforcement occurs (~half of SEC orders) — showing FinCEN's discretionary gate would routinely bite. It does **not** size how often the components are sub-$1M (see next bullet).
- **The frozen DB cannot size the sub-$1M population — stated plainly rather than laundering a number.** `sec_orders.total_sanctions_collected` is populated **0/1011**; `cftc_orders.sanctions_collected` is populated only **2/148** (and, notably, both populated values — $290,000 and $240,000 — are themselves sub-$1M), so the CFTC sanction-size distribution remains unmeasurable. The only indirect path (implied sanction = award_dollar ÷ non-redacted award_pct, outcome=awarded) yields **n=2**, and both implied sanctions are >$1M ($2.0M, $3.3M) — uninformative on the sub-$1M tail. `aggregate_award_dollar` at order level = 32/1011; `award_pct` non-redacted = 32. IRS `irs_annual_stats` (FY2015–2024) reports only aggregate proceeds, no per-action sizes. The DB returns a **negative finding**: it cannot measure the action-size distribution. That negative finding is itself the argument — the comment rests on design contrast + FinCEN's in-rule concession, and **asks FinCEN to publish the distribution of BSA/IEEPA/TWEA/Kingpin action sizes** (a §VI "better baseline data" request), since FinCEN holds that data and has not published it.
- **We do NOT assert a "% of BSA actions below $1M" figure.** No such statistic was located as a verbatim FinCEN preamble concession (full FR text searched: "below $1" = 0 sizing hits; no percentage). The only confirmed acknowledgments are the codified prong (C) text and a *conditional/illustrative* preamble restatement at p.16332–33 ("would include instances when covered actions may individually result in monetary sanctions less than $1,000,000 each … For example … each with total sanctions of $500,000"). Any frequency figure is a LEAD until verified against an OFAC/FinCEN enforcement dataset.

### (4) The specific superior fix — tied to how SEC already does it
1. **Replace "may treat" with "will/shall treat"** in (a)(3)(iii), mirroring SEC's mandatory verb (below) — converting a discretionary grace into a whistleblower right.
2. **Drop the whistleblower-uncontrollable conjunct (B)** ("successfully enforced at substantially the same time") in favor of SEC's single test — and where FinCEN keeps a timing factor, **define a 12-month bright line** for "substantially the same time" (responsive to RFC #2), rather than leaving it to case-by-case discretion.
3. **Adopt SEC's deeming rule** (21F-4(d)(2)): expressly count subsequent same-facts proceedings that individually result in ≤$1,000,000 toward/within the covered action.
4. **Consider indexing the $1M threshold** to inflation (the statutory floor cannot be changed by rule, but FinCEN can address erosion; secondary ask).

---

## Comparator throughline (primary-sourced)
SEC Rule **17 CFR 240.21F-4(d)(1)** aggregates **by rule**: *"the Commission **will treat** as a Commission action two or more administrative or judicial proceedings brought by the Commission if these proceedings arise out of the same nucleus of operative facts"* — mandatory verb, **single-prong** test (verbatim against primary CFR via Cornell LII). And **(d)(2)**: *"the Commission **will deem** as part of the Commission action … any subsequent Commission proceeding that, individually, results in a monetary sanction of $1,000,000 or less, and that arises out of the same nucleus of operative facts"* (verbatim, same source). SEC adopted by-rule aggregation in 2011 (Release 34-64545) specifically so that smaller related actions combine into one compensable action — expanding award availability.

**Throughline:** FinCEN "may"-aggregation + restrictive gate (incl. WB-uncontrollable timing prong B) ↔ SEC "will"-aggregation + single same-nucleus test + explicit sub-$1M deeming ↔ broader effective coverage of fragmented AML enforcement → a credible incentive for multi-action tips. FinCEN should mirror SEC's mandatory, single-test design.

---

## Verification against primary sources

Four refutable claims were each checked against primary sources. **All four hold.** Two precision reframes were adopted (neither refutes the claim; both strengthen it).

| # | Claim | Verdict | Verification & reframe adopted |
|---|---|---|---|
| 1 | 1010.930(a)(3)(iii) makes aggregation DISCRETIONARY ("may") and gated by a conjunctive test incl. a WB-uncontrollable "same time" prong (PDF p.86–87). | **SURVIVES** | Verified verbatim vs NPRM PDF p.87 (FR doc 2026-06271): "may," conjunctive "and," exact timing-prong text. **Precision reframe adopted:** prong (C) is a *descriptive carve-out* (defines the sub-$1M population in scope), NOT a third gate. "Triple-conjunctive gate" overstated the hurdle count by one → reframed as a **two-part restrictive gate (A facts AND B time)**, with (C) as FinCEN's in-rule concession. Harm rests on "may" + (A)+(B), all verified. |
| 2 | SEC 21F-4(d)(1) aggregates BY RULE ("will treat … same nucleus") and (d)(2) "will deem" subsequent sub-$1M proceedings — mandatory verb, single-prong. | **SURVIVES** | Verified verbatim against two independent primary sources (Cornell LII + eCFR snippet). (d)(1) sole condition = "same nucleus of operative facts"; no respondent-identity / timing requirement → "single-prong" accurate. (d)(2) verbatim absorbs proceedings "individually … $1,000,000 or less." No refutation found; contrast STRENGTHENED. Caveat (scope, not refutation): this verdict covers only the SEC text, not the DB-sizing gap (separately flagged). |
| 3 | Frozen wb.db CANNOT size the sub-$1M population: sanction-size cols 0/1011 (SEC), 2/148 (CFTC, both populated values sub-$1M); implied-sanction back-out n=2, both >$1M. | **SURVIVES** | DB silence reproduced (0/1011 SEC; only 2/148 CFTC populated — and both of those are themselves sub-$1M, so still cannot characterize the distribution). n=2 is the genuine ceiling (ids 2605: $1.0M@30%→$3.33M; 3060: $600k@30%→$2.0M). A new angle tried (award_dollar bounds sanction in [award/0.30, award/0.10]) collapses — by construction an awarded SEC claimant's action already exceeds $1M; redacted pcts straddle. **Reframe adopted:** DB is NOT fully silent — it CAN show aggregation is COMMON (count>1 = 484/1011 = 47.9%; related-action = 375/1011 = 37.1%). Added as positive descriptive evidence that the "may"-gate would routinely bite. "Cannot size sub-$1M tail" remains literally true. |
| 4 | NO verified FinCEN preamble statistic that "many BSA actions fall below $1M"; only the codified prong (C) is confirmed; any % is an unverified LEAD. | **SURVIVES** | Full 319KB FR raw text pulled from GPO and searched exhaustively: NO quantitative sizing statement ("below $1" = 0 hits; no %/count). Near-misses ("fall below," "majority," "many of," "de minimis") all concern small-entity/RFA or affected-party populations, not action dollar-size. **Precision reframe adopted:** there are TWO acknowledgments — codified (C) AND a conditional preamble restatement at p.16332–33 — but BOTH only acknowledge sub-$1M as a *contemplated fact pattern*, neither sizes it. **CAUTION:** `nprm_section_index.md` lines 64/205 contain "many BSA actions fall below $1M" with NO page-cite — an unsourced analyst inference; do NOT cite the index for that proposition. |

### FP risks logged (and how this draft avoids them)
- **PRIMARY:** implying we quantified the sub-$1M share — we explicitly cannot (size cols 0/1011 SEC, only 2/148 CFTC; implied n=2 both >$1M). Framed as capability gap + data request, never a number.
- **SECOND:** asserting a verbatim FinCEN preamble "many BSA actions <$1M" concession — not located; only codified (C) + conditional p.16332–33 restatement used.
- **THIRD:** two unverified propositions excluded — the "$300M Financial Integrity Fund cap" is **SEC's** feature (15 U.S.C. 78u-6(g)(3)), NOT FinCEN's (FinCEN Fund has no stated cap); the "91 FR 16379 worked example" cite is unverified.
- **FOURTH:** the $1M threshold is statutory (31 U.S.C. 5323(a)(1)) and not changeable by comment — indexing is a secondary ask; the comment targets the AGGREGATION methodology, the lever FinCEN controls per RFC #2.
- **FIFTH:** claims are textual/legal + descriptive, NOT causal — framed as such throughout.

### Fabrications avoided (do not reproduce)
- The "$300M Financial Integrity Fund cap" is SEC's (15 U.S.C. 78u-6(g)(3)), **not** FinCEN's. Not used.
- The "91 Fed. Reg. 16379 worked example" cite is unverified. Not used.
- No quantitative "many BSA actions <$1M" preamble statistic asserted.

---

## Related comment directions
- **fincen_data_request_action_sizes** — §VI "better baseline data" comment asking FinCEN to publish the distribution of BSA/IEEPA/TWEA/Kingpin action sizes (and the sub-$1M share) — the data FinCEN holds and we cannot derive from the frozen DB.
- **fincen_threshold_indexing** — standalone comment on the flat, un-indexed $1M covered-action threshold (31 U.S.C. 5323(a)(1)) — erosion over time vs. SEC/CFTC $1M thresholds; what a rule-level mitigation could look like.
- **fincen_conjunctive_timing_prong** — deeper dive on prong (B) "successfully enforced at substantially the same time" as a WB-uncontrollable, prosecution-sequencing-driven gate — quantify multi-action AML enforcement sequencing from public DOJ/Treasury press-release timing if obtainable.
