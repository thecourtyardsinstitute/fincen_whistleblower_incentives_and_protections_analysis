# Findings — Keep the award amount bounded and reviewable

**Headline:** FinCEN's unappealable, factor-driven discretionary award *amount* (31 CFR 1010.930(g)(1)) risks recreating the IRS **§7623(a) discretionary track** — which in FY2024 paid roughly **160× less per award payment** than the mandatory **§7623(b) track** — and should be bounded by the **$15M (e)(3)(iv) rebuttable presumption** *plus* **abuse-of-discretion review of the amount on the CFTC model (17 CFR 165.13(a) / 7 U.S.C. 26(f))**, since FinCEN's amount-carve-out tracks SEC but rejects CFTC's reviewable-amount design.

---

## Comment: Keep the award amount bounded and reviewable — don't let (g)(1) discretion collapse toward the IRS discretionary-track outcome

### (1) The specific NPRM problem — 31 CFR 1010.930(g)(1) with (e)(3)(i)/(iv) [§IV RFC #9, #8]

The proposed rule pairs a mandatory-once-eligible award range with broad, partly unreviewable discretion over the amount:

- **(e)(3)(i):** "FinCEN **WILL** make an award … in an aggregate amount of not less than ten (10) percent and not more than thirty (30) percent" of collected sanctions — mandatory *once a whistleblower is eligible* (verified, nprm_section_index.md line 98).
- **(e)(3)(iv):** a **rebuttable presumption of the maximum 30%** where 30% of collected sanctions is **≤ $15,000,000**, unless paying the max would undermine integrity/objectives (verified, line 101).
- **(g)(1):** "any determination (whether/to-whom/amount) is FinCEN's discretion"; a final determination may be appealed to a U.S. Court of Appeals within 30 days — **EXCEPT the AMOUNT of an award**, which is **not appealable** (verified, lines 130, 133).

The contestable surface is the *combination*: the **amount** is set by discretionary (e)(3)(iii) factors and is **unreviewable**. This is not a complaint that the award is discretionary in existence — once eligible, (e)(3)(i) makes it mandatory — but that the *amount* is both factor-driven and beyond review. RFC #8 asks whether the (e)(3)(iii) factors are right; RFC #9 asks whether the $15M presumption ceiling is right.

### (2) Why this harms the program objective — the mechanism

An unappealable, factor-driven discretionary amount — *if the (e)(3)(iv) presumption is weakened or read narrowly* — drifts the regime toward a purely discretionary-amount track. We have a real-world analog for what unfettered discretion over *amount* produces: the IRS bifurcated statute.

- **§7623(b)** is a **mandatory** floor: "such individual **shall** … receive … at least 15 percent but not more than 30 percent of the proceeds," 26 U.S.C. 7623(b)(1), with **Tax Court review** (verified, Cornell LII).
- **§7623(a)** is **discretionary**: "is **authorized to pay such sums as he deems necessary**," 26 U.S.C. 7623(a) — **no statutory percentage floor** (the ≤15% is a *regulatory* program ceiling under Treas. Reg. 301.7623, not statutory).

The discretionary track is the high-volume, low-payout track. Recreating that structure would undercut the incentive value of FinCEN's program for the median whistleblower, who needs a predictable, reviewable expected payout to justify the career and retaliation risk of reporting.

### (3) Data + evidence (descriptive, honest denominators)

From the comparative DB (`02build/wb.db`, `irs_annual_stats`; reproduced by `src/irs_a_vs_b.py`), verified byte-for-byte against the primary source (**IRS Publication 5241 Whistleblower Office Annual Reports, Table 1**). All four dollar-years are now primary-verified (2026-06-01): FY2024 (`p5241.pdf`, p.16, saved at `data/p5241_FY2024_verified.pdf`), FY2023 (`p5241--2024.pdf`), FY2022 (`p5241--2023.pdf`), FY2021 (`p5241--2021.pdf`) — every count, award-dollar, and proceeds cell matches the DB exactly:

**FY2024 (verified primary source):** §7623(a) discretionary track = **84 awards / $3,000,858 paid** → **~$35,724 per award payment**; §7623(b) mandatory track = **21 awards / $120,451,124 paid** → **~$5,735,768 per award payment**. That is a **~160.6× gap**. IRS's own words: *"In FY 2024, while only 20% of the number of award payments made involved IRC section 7623(b) claims, the IRC section 7623(b) claims comprised over 97% of the award amount paid."*

**Robustness — the divergence holds and widens every FY with the (a)/(b) dollar split (FY2021–2024, the only years dollars are populated):**

| FY | (a) per payment | (b) per payment | ratio | (a) share of awardees | (a) share of $ |
|---|---|---|---|---|---|
| 2021 | $55,636 | $1,364,937 | 24.5× | 88.8% | 24.5% |
| 2022 | $31,299 | $1,324,348 | 42.3× | 80.3% | 8.8% |
| 2023 | $21,883 | $4,123,825 | 188.4× | 82.6% | 2.5% |
| 2024 | $35,724 | $5,735,768 | 160.6× | 80.0% | 2.4% |

**Count series corroborates (FY2017–2024):** the discretionary (a) track is **80–89% of paid awardees every year** while taking a *minority* of dollars (2.4–24.5%). So the discretionary track is the high-volume, low-per-claimant track in every observed year. **Realization-rate angle:** (b) consistently pays a higher % of collected proceeds (22.5–26.5%, within the 15–30% statutory band) than (a) (6.8–18.7%) — (a) claimants get less *both* because cases are smaller *and* because the rate is lower/discretionary.

**Size × rate decomposition (the decisive honesty check).** Decomposing the per-payment ratio into a case-**size** component (proceeds-per-claimant; the mechanical routing effect) and an award-**rate** component (% of proceeds paid; the discretionary effect):

- FY2024: 160.6× ≈ **106.3× (size)** × **1.51× (rate)** — size **log-share 92%**
- FY2023: 188.4× ≈ 133.1× × 1.42× — size log-share **93%**
- FY2022: 42.3× ≈ 31.1× × 1.36× — size log-share **92%**
- FY2021: 24.5× ≈ 7.1× × 3.48× — size log-share **61%** (idiosyncratic; see below)

In 3 of 4 years **~92% of the multiplier (log-share) is statutory case-size routing**, not discretionary underpayment (the attribution is on a log scale: size ≈ 92%, rate ≈ 8%, for FY2022–2024). The genuine discretionary signal is the *rate* component — robust in **direction** every year (rate-ratio >1 all four years, geometric mean ≈ 1.5×) — which maps cleanly to FinCEN (g)(1)'s unappealable discretionary amount. **FY2021 is the outlier (size only 7.1×): the FY2021 report's own footnote explains it — "two Pre-enactment IRC §7623(a) awards which were capped at $2 million" inflated (a) proceeds and pushed (a)'s realization rate down to 6.8%. The robust years are FY2022–2024.**

**Honest framing.** This is **descriptive cross-program contrast, NOT causal.** The IRS split is largely *mechanical* — (b) requires >$2M in dispute and (for individuals) >$200K gross income (26 U.S.C. 7623(b)(5)), so larger cases route to (b). The DB cannot attribute *why* a claimant landed in (a) vs (b). Four further honesty points, all primary-verified 2026-06-01:
- **The unit is "award," not "whistleblower."** Pub 5241 Table 1 reports a separate "Claim Numbers Related to Awards" row: **225 (a) / 475 (b) / 700** in FY2024. So the 21 (b) "awards" bundle 475 underlying claim numbers; the figure is **per award (determination/payment), not per unique whistleblower** (unrecoverable from published aggregates).
- **Disaggregation inflates the count and *understates* per-award (b).** The report: *"Over 89% of the awards paid ($109.4 million) in FY 2024 were payments for disaggregated award determinations — payments the Whistleblower Office was able to make early."* Splitting a determination into more early payments raises the (b) count and lowers per-award (b), so the gap is **conservative**, not inflated. (The report's 89% is of **total** awards paid, $109.4M of $123.5M.)
- **No distribution is available — skew cannot be tested.** §6103 bars publishing individual-whistleblower data; only aggregates appear, so there is **no median and no size bracket**. The IRS itself warns amounts swing *"especially when a small number of high-dollar claims are resolved in a single year."* The mean-based 160× therefore cannot be checked for outlier-skew; the **skew-immune statistic is the count share** (80–89% (a) every year), which the comment leads on.
- **The multiplier is unstable; only the floor is robust.** Across the four years the ratio is 24.5×/42.3×/188.4×/160.6× (geometric mean ≈ 75×; 95% single-year range ≈ **11×–533×**; min observed 24.5×). So **"160×" must never be cited as precise** — the defensible claim is *"tens-to-hundreds-fold, at least ~10–24× in every observed year"* plus the rate-component discretionary signal.

*(On timing: the proceeds row is labeled "Proceeds Collected **for Awards Paid**" — proceeds matched to those specific awards, not a same-calendar-year flow; the report confirms "the year in which an award is paid is generally not the year in which collections occurred." So award$ ÷ proceeds$ is a valid within-award realization rate, not a mismatched-cohort ratio.)*

### (4) The specific superior fix

**Keep the (e)(3)(iv) rebuttable presumption AND make the award amount reviewable for abuse of discretion** — so (g)(1) discretion cannot collapse toward the IRS discretionary-track outcome:

- **Preserve the $15M presumption (e)(3)(iv)** as written. It is the direct analog to **SEC Rule 21F-6(c)**'s rebuttable presumption of the statutory maximum; SEC's threshold is **$5M** (17 CFR 240.21F-6(c) — the SEC presumption is keyed identically to 30%-of-collected and *gated* on the absence of negative factors), so FinCEN's $15M is exactly **3× SEC's** (the 0.30 cancels) — a whistleblower-favorable design (verified, nprm_section_index.md line 112). This is the right instinct; RFC #9 invites comment on the exact ceiling, which appears well-calibrated to large BSA action sizes.
- **Make the amount reviewable for abuse of discretion**, following the **CFTC model: 17 CFR 165.13(a)** — a Final Order "including whether, to whom, **or in what amount** to make whistleblower awards, may be appealed" to a U.S. Court of Appeals within 30 days (verified, Cornell LII; statute 7 U.S.C. 26(f), deferential APA §706 review). CFTC is purely discretionary with *no* presumption, yet still makes the **amount judicially reviewable**. FinCEN's (g)(1) carve-out **tracks the SEC model** (15 U.S.C. 78u-6(f) uses the identical Dodd-Frank carve-out — SEC's amount is *also* unappealable in-range) but **rejects the CFTC model**. A commenter wanting meaningful review of the discretionary (e)(3)(iii) factors should urge FinCEN to follow **CFTC, not SEC**. A deferential abuse-of-discretion standard preserves FinCEN's discretion while giving whistleblowers the predictability that drives reporting.

### Comparator throughline (NPRM design ↔ existing-program design ↔ outcomes)

IRS §7623(b) (mandatory 15–30% floor, Tax Court review) **bounds discretion** with a percentage range + reviewability — and produces the large, predictable per-claimant awards that incentivize insiders; its §7623(a) discretionary sibling, with no statutory floor, produces ~$36K/payment. FinCEN's (e)(3)(iv) $15M presumption is on the favorable side. But pairing it with an **unappealable amount** (g)(1) removes the reviewability backstop — a design FinCEN shares with SEC but that **CFTC declines** (CFTC keeps the amount judicially reviewable). Keep the presumption; adopt CFTC-style amount review.

---

## Robustness and verification

Four load-bearing claims were each checked against the primary sources. One was incorrect and is reframed (the SEC comparator); the others hold or are qualified. The quantitative IRS finding stands independently.

### Claim 1 — FY2024 ~160× per-payment gap, byte-for-byte vs Pub 5241 Table 1 — **qualified (core holds)**
- **Verification:** Table 1 independently re-extracted from Pub 5241 matches the DB and claim exactly ((a) 84/$3,000,858/17.4%; (b) 21/$120,451,124/26.3%; total 105/$123,451,982/26.0%); $3,000,858/84 = $35,724.5, $120,451,124/21 = $5,735,768, ratio 160.56×. "Byte-for-byte" and "~160×" are accurate.
- **Why qualified, not unconditional:** (1) **wrong noun** — figures are per-award-**payment/determination**, not per-unique-whistleblower (over 89% of FY2024 *total* awards paid — $109.4M — were early disaggregated payments; 475 (b) claim numbers underlie 21 (b) "awards," per Table 1's own claim-number row). (2) **multiplier volatility** — 25×/42×/188×/161× across FY2021–24; only direction + order-of-magnitude is robust. (3) cosmetic $35,724 vs $35,725 (both 35,724.5 rounded). (4) descriptive not causal — split is statutory.
- **Framing adopted:** stated as "per award payment," "tens-to-hundreds-×, ~160× in FY2024," with the disaggregated-partials and statutory-split caveats inline (see §(3)).

### Claim 2 — Divergence is robust (>10× every dollar-year, not a single datapoint) — **holds**
- **Verification:** (1) N-fragility — to fall below 10× requires removing 59.2% of (b) dollars in the weakest year (FY2021), 76.4%/94.7%/93.8% in the others; no single large recovery breaks the floor in any year. (2) disaggregated-partials cut the *wrong way* for any objection — splitting one award across more payment-counts *inflates* the (b) denominator and *lowers* per-payment (b), making the gap **conservative**. (3) small-N (4 dollar-years) corroborated by the 8-year COUNT series (a = 80–89% every year). All four multipliers reproduce byte-for-byte from the DB; FY2024 matches Pub 5241.
- **Framing adopted:** load-bearing assertion is the **>10× order-of-magnitude floor** (robust, conservative, direction-stable), not the individual precise multipliers. Stated that way in §(3).

### Claim 3 — FinCEN's unappealable amount is NARROWER THAN BOTH SEC and CFTC — **incorrect, corrected**
- **Verification vs primary statute:** FinCEN and SEC use **identical** Dodd-Frank carve-outs. **31 U.S.C. 5323(f)(2)(A)** and **15 U.S.C. 78u-6(f)** both read "…except the determination of the amount of an award if the award was made in accordance with subsection (b)…" (15 U.S.C. 78u-6(f) re-verified via Cornell LII: SEC's amount is **not** appealable when in-range). **CFTC — 7 U.S.C. 26(f) / 17 CFR 165.13(a)** has **no carve-out**: "in what amount … may be appealed," reviewed under APA §706. So FinCEN is **NOT narrower than SEC** (statutorily identical) — it is narrower than **CFTC only**. The claim's "narrower than BOTH" and its "SEC amount is reviewable for abuse of discretion" premise are **false**.
- **Corrected framing (the now-correct, smaller comment point):** "FinCEN 1010.930(g)(1) makes the award amount unappealable when within the 10–30% range — **tracking the SEC model** (15 U.S.C. 78u-6(f)) but **rejecting the CFTC model** (7 U.S.C. 26(f) / 17 CFR 165.13(a)), where the amount IS judicially reviewable under deferential APA §706. A commenter wanting meaningful review of the discretionary (e)(3)(iii) factors should urge FinCEN to follow CFTC, not SEC." This single-comparator framing is now used in §(4) and the throughline.
- The "SEC amount determinations are reviewable for abuse of discretion" rendering was a propagated error, corrected against 15 U.S.C. 78u-6(f). This legal correction does **not** touch the IRS quant finding, which stands on Pub 5241.

### Claim 4 — The (a)/(b) gap is partly mechanical (statutory thresholds) and descriptive, not causal — **holds (strengthened)**
- **Verification:** numbers verified vs DB and 26 U.S.C. 7623 (Cornell LII). The size×rate decomposition shows the gap is *predominantly* mechanical: FY2024 160.6× ≈ 106.3× (size) × 1.51× (rate); on a log-share basis **~92% of the multiplier (3 of 4 years) is statutory case-size routing** (see §(3)). So the caveat is, if anything, **understated** ("predominantly," not just "partly" mechanical). Reading 160× as "discretion causes underpayment" would be exactly the laundering this analysis refuses to do — the comment refuses it.
- **Framing adopted:** the discretionary throughline survives on the **rate/realization + unappealability** dimension, NOT the headline 160×. The decomposition is stated explicitly in §(3) so a reviewer cannot accuse the analysis of overclaiming.

### Caveats summary
- SEC 21F-6(c) "$5M" — primary-verified vs 17 CFR 240.21F-6(c); $15M is exactly 3× $5M. The "~75% awardees" gloss is the SEC's *2020* "vast majority (in number)" rendering and is not load-bearing here; cite the structural point (SEC uses a rebuttable max-presumption), not a precise share.
- FY2021–2023 per-year figures — all three years (counts, award $, proceeds) re-fetched from their own primary Pub 5241 reports and match the DB **byte-for-byte**.
- Do not assert FinCEN discretion *causes* underpayment — only that an unbounded/unreviewable discretionary amount *correlates* with the low-per-claimant outcome (descriptive analog).
- Do not cite "160×" as precise: the multiplier ranges 24×–188× across four years (geom. mean ≈75×; min 24.5×). Use "tens-to-hundreds-fold, ≥~10–24×/yr."
- "Per award," never "per whistleblower": Table 1's separate claim-number row (475 (b) claim numbers under 21 awards) makes the unit explicit.

## Related questions (logical next steps)
1. **The no-NoCA unreviewable gap** — the upstream-discretion gap: a whistleblower whose tip never produced a NoCA has nothing to appeal ((g)(1) presupposes a Final Determination / posted NoCA); no enumerated RFC invites a no-NoCA contest mechanism (nprm_section_index.md line 134).
2. **The $15M presumption calibration** — RFC #9 deep-dive: is $15M (≈3× SEC's $5M) well-calibrated to actual BSA/AML action sizes? SEC/CFTC award-size distributions can test whether the presumption reaches SEC's ~75% awardee coverage.
3. **The appeal-record exclusion of other-agency materials** — (g)(3) excludes other-agency-held + BSA-reported materials from the appeal record, limiting review of "led-to-enforcement" findings that turn on OFAC/DOJ-held facts (nprm_section_index.md line 135).
