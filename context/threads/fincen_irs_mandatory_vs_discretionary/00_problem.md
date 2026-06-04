# Thread: Keep the award amount bounded and reviewable — don't let (g)(1) discretion collapse toward the IRS discretionary-track outcome

> Anchor for the FinCEN whistleblower NPRM comment on **31 CFR 1010.930(g)(1)** + **(e)(3)(i)/(iv)** [§IV RFC #9, #8].
> All NPRM claims anchored to `context/src/nprm_section_index.md` (§1010.930(e)/(g)).
> All FY2021–2024 Pub 5241 figures verified against the primary reports; the size/rate decomposition puts ~92% of the FY2024 multiplier on statutory case-size routing; the denominator is per-award; the multiplier is stated as an order of magnitude; the SEC $5M presumption and the realization-rate timing are both primary-verified.

## Problem
- **NPRM provision:** `31 CFR 1010.930(g)(1)` (FR p.102) with `(e)(3)(i)` and `(e)(3)(iv)` (FR p.96–98). §IV RFC **#9** (is the $15M presumption ceiling right?) and **#8** (are the (e)(3)(iii) factors right?).
- **What it proposes / the design choice:**
  - **(e)(3)(i):** "FinCEN **WILL** make an award … in an aggregate amount of not less than ten (10) percent and not more than thirty (30) percent" of collected sanctions — mandatory **once a whistleblower is eligible**.
  - **(e)(3)(iv):** a **rebuttable presumption of the maximum 30%** where 30% of collected sanctions is **≤ $15,000,000**, unless paying the max would undermine integrity/objectives (verified, nprm_section_index.md line 101).
  - **(g)(1):** any determination (whether/to-whom/amount) is FinCEN's discretion; a final determination may be appealed to a U.S. Court of Appeals within 30 days — **EXCEPT the AMOUNT of an award**, which is **not appealable** (verified, lines 130, 133).
- **Why it is contestable:** the *amount* is set by discretionary (e)(3)(iii) factors and is **unreviewable**. The contestable surface is the **combination** — factor-driven discretionary amount + no appeal of the amount — NOT the existence of an award (per index line 111, (e)(3)(i) is mandatory-once-eligible, not a naked "may decline to pay"). RFC #8 asks whether the factors are right; RFC #9 asks whether the $15M ceiling is right.

## Why it harms (the mechanism)
- **Who is harmed / which program objective:** the **median whistleblower** and the program's **deterrence/incentive objective**. Insiders accept career and retaliation risk only against a *predictable, reviewable* expected payout.
- **How the design produces the harm:** an unappealable, factor-driven discretionary *amount* — **if the (e)(3)(iv) presumption is weakened or read narrowly** — drifts the regime toward a purely discretionary-amount track. The real-world analog for what unfettered discretion over *amount* produces is the IRS bifurcated statute: **§7623(a)** (discretionary, "such sums as he deems necessary," no statutory percentage floor) is the **high-volume, low-payout** track; **§7623(b)** (mandatory 15–30% floor, Tax Court review) concentrates nearly all the dollars in ~20% of awardees.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| IRS (a) vs (b) per-claimant award $, count share, realization rate | `02build/wb.db` `irs_annual_stats` → `data/irs_a_vs_b_per_claimant.csv` (via `src/irs_a_vs_b.py`, read-only) | dollar split FY2021–2024 only (4 FYs); awardee counts FY2017–2024 (8 FYs); FY2015–16 totals only |
| FY2024 headline (primary-source verification) | `data/p5241_FY2024_verified.pdf` (IRS Pub 5241, FY2024 WBO Annual Report, Table 1, p.16) | matches DB byte-for-byte; report's own "20% of payments / 97% of dollars" sentence |
| 26 U.S.C. 7623(a)/(b) statutory structure | Cornell LII (verified this run) | (a)'s ≤15% is *regulatory* (Treas. Reg. 301.7623), NOT statutory |
| CFTC amount-appealability comparator | 17 CFR 165.13(a) / 7 U.S.C. 26(f) (Cornell LII, verified) | CFTC amount IS judicially reviewable (APA §706) |
| SEC amount-appealability comparator | 15 U.S.C. 78u-6(f) (Cornell LII, verified this run) | SEC amount is **NOT** reviewable in-range — same Dodd-Frank carve-out as FinCEN |
| SEC 21F-6(c) $5M presumption / ~75% awardee reach | `context/schema/sec.md` | $5M primary-verified vs 17 CFR 240.21F-6(c); ~75% awardee gloss is the SEC's own "vast majority" rendering, not load-bearing |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **SEC §7623(b) / IRS mandatory track:** bound discretion with a percentage RANGE + reviewability → large, predictable per-claimant awards.
- **IRS §7623(a) discretionary track:** no statutory floor → ~$36K/claimant (FY2024), 80% of the people, 2.4% of the dollars.
- **So FinCEN's choice implies:** an unappealable amount (g)(1) removes the reviewability backstop. CFTC keeps the amount judicially reviewable; SEC does not (same carve-out as FinCEN). The favorable instinct is the $15M (e)(3)(iv) presumption — keep it; add CFTC-style amount review.

## Analysis plan (what src/ does)
- `src/irs_a_vs_b.py` → queries `wb.db` `irs_annual_stats` read-only → derives per-claimant $, ratio, count/dollar share, realization rate per FY → `data/irs_a_vs_b_per_claimant.csv`.
- No LLM augmentation needed — this is an annual-stats quant thread.

## The fix (specific, superior, evidenced)
- **Proposed change:** **keep the (e)(3)(iv) $15M rebuttable presumption AND make the award amount reviewable for abuse of discretion**, following the **CFTC model (17 CFR 165.13(a) / 7 U.S.C. 26(f))** where "in what amount" is appealable under deferential APA §706 review.
- **Why superior:** preserves FinCEN's discretion while restoring the predictability that drives reporting; the presumption is the WB-favorable instinct (analog to SEC 21F-6(c)), and amount-review is the backstop FinCEN's (g)(1) uniquely removes relative to CFTC.
- **Evidence it works:** IRS §7623(b) (mandatory floor + Tax Court review) produces the large per-claimant awards; CFTC retains amount-review despite being purely discretionary with no presumption.

## Headline numbers (verified)
| Metric | Value | Source (verified) |
|---|---|---|
| FY2024 §7623(a) per award payment | ~$35,724 ($3,000,858 / 84) | IRS Pub 5241 FY2024 Table 1, matches DB |
| FY2024 §7623(b) per award payment | ~$5,735,768 ($120,451,124 / 21) | IRS Pub 5241 FY2024 Table 1, matches DB |
| FY2024 (b)/(a) ratio | ~160.6x | derived |
| (a) share of paid awardees, FY2017–2024 | 80–89% every year | DB count series |
| (b)/(a) ratio every dollar-year FY2021–24 | 24.5x / 42.3x / 188.4x / 160.6x (all >10x) | DB |
| FY2024 size×rate decomposition of the 160.6x | ≈106.3x (mechanical case size) × 1.51x (realization rate); size **log-share ~92%** | derived |

## Open questions / honest caveats
- **DESCRIPTIVE, NOT CAUSAL.** The (a)/(b) split is statutory ((b) needs >$2M dispute + >$200K income), so the gap is **predominantly mechanical** (size decomposition: **~92% (log-share)** of the FY2024 multiplier is case-size routing, ~1.5x is the discretionary realization-rate). (The correct decomposition is the log-share ~92%, not an additive "~99%" from reading 1.51÷160.6.) The comment must NOT assert discretion *causes* underpayment.
- **Multiplier is unstable — cite order-of-magnitude only:** the 4 dollar-years give 24.5x/42.3x/188.4x/160.6x (geom. mean ≈75x; 95% single-year range ≈11x–533x; min 24.5x). Robust claim = direction + ≥~10–24x every year, **never** the precise "160x." FY2021 is idiosyncratic (two pre-enactment $2M-capped (a) awards inflate (a) proceeds, per the FY2021 report footnote).
- **Per-award (determination/payment), not per-whistleblower:** Pub 5241 Table 1 has a separate "Claim Numbers Related to Awards" row (225 (a) / 475 (b) / 700 in FY2024). Over 89% of FY2024 *total* awards paid ($109.4M) were early disaggregated payments — which *inflates* the (b) count and makes the gap conservative. Per-unique-whistleblower is unrecoverable (§6103 bars individual data → no median, no distribution; skew untestable, so the comment leads on the skew-immune **count share**).
- **Timing:** realization rate (award$ ÷ proceeds$) is a valid within-award ratio — Table 1's row is "Proceeds Collected *for Awards Paid*" (matched to those awards), not a same-year flow.
- **SEC 21F-6(c) $5M:** primary-verified vs 17 CFR 240.21F-6(c); $15M = exactly 3× $5M. All FY2021–2024 figures are also primary-verified against their own Pub 5241 reports.
- **Related questions:** the no-NoCA unreviewable gap; the $15M presumption calibration; the appeal-record exclusion of other-agency materials.
