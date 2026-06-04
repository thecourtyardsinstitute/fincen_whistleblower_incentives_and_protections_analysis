# 03 — Disaggregating `denial_category='untimely'`: only 40 of 70 are the 90-day clock

> Follow-up to `00_problem.md` / `02_timeliness_comment_FILING.md`. Built 2026-06-01 (post-filing).
> Script `src/denial_ground_extraction.py` (read-only over frozen `wb.db`) →
> `data/untimely_ground_classification.jsonl` (per-claimant) + `data/untimely_ground_summary.json`.

## The question
The filed comment leans on **"70 of 798 SEC denials (≈9%) are coded `untimely`"** as *the realized cost
of a 90-day-clock regime.* But `denial_category` is a single blunt label: it does **not** separate the
**90-day Form WB-APP filing clock** (Rule 21F-10(b) — the direct analog of NPRM §1010.930(d)(1), the
provision this thread attacks) from other grounds the coder also tagged `untimely`. So the 70 could be
overstating the count that actually bears on the (d)(1) clock.

## Method
There are only 70 orders and each `denial_reason_text` is short (≤1500 chars). The cheapest *and* most
accurate route is direct LLM reading (the "Method 2 / LLM classification" option), done in-context — no
API call or PDF pass needed. Every order was read and assigned an adjudicated ground + a boolean
`ninety_day_operative` (is the 90-day WB-APP clock an explicitly stated denial ground?). A deterministic
keyword pass runs alongside as an auditable cross-check (**68/70 agreement**; the 2 disagreements both
confirm the LLM read — see below).

## Result

| Ground (operative in the captured text) | N | Share of 798 |
|---|---:|---:|
| **90-day award-application clock** (21F-10(b) ≈ §1010.930(d)(1)) | **40** | **5.0%** |
| No-causation only (no timeliness ground in text) | 23 | 2.9% |
| Not-a-whistleblower / form-and-manner (21F-9, 21F-2) | 3 | — |
| Dodd-Frank pre-2010 effective-date bar | 2 | — |
| Unclear / text too thin | 2 | — |
| **Total `untimely`-coded** | **70** | **8.8%** |

Of the **40** genuine 90-day cases: **23** state the deadline as the sole/primary ground; **17** pair it
with a no-causation ground (denied on both). The SEC waiver doctrine (21F-8(a) "extraordinary
circumstances beyond the claimant's control") is engaged in ~14–18 of the 40 — the subset the filed
comment already quotes.

## Two corrections this forces

1. **The headline number is inflated.** The 90-day clock is an operative denial ground in **40 of 70**,
   ≈**5%** of denials — not 9%. The defensible claim is: *"The SEC's 90-day award-application clock is the
   operative denial ground in 40 of 798 coded denials (a floor — the count is denial-ground coding, and
   `denial_reason_text` is truncated). FinCEN copies that clock without SEC's 21F-8(a) waiver valve."*
   ~23 of the 70 are pure no-causation denials carrying the wrong label and should not be cited as
   90-day-clock costs.

2. **"Untimely initial reporting" is the wrong second category — it barely exists as a denial ground.**
   Reporting delay at the SEC is a **21F-6 award-*reduction* factor** (the schema's `factor_delay_present`
   column), not a denial. The only near-miss among the 70 is **claimant 2083** (the 120-day
   internal-report-to-TCR lookback, 21F-4(b)(7)) — still not the 90-day WB-APP clock. So the real
   contamination in the bucket is *no-causation mis-labels* and the *pre-2010 bar*, not initial-reporting
   delay.

## Effect on the thread's argument
The argument **strengthens**, not weakens: 40 claimants were denied on a clock that, at the SEC, is paired
with a waiver valve (21F-8(a)) FinCEN omits — and FinCEN's own projected pipeline is ~15 apps/yr, so even
40 over the SEC's history is proportionally large. The fix (codify a 21F-8(a)-style good-cause valve +
duty to notify identified WBs) is unchanged. Only the **denominator framing** needs the correction above.

## Status / what to do
The comment is **already FILED** (deadline 2026-06-01). This is a post-filing accuracy refinement:
- Recorded as a verified limitation here + in `data/`.
- If a revised/-supplemental version is ever submitted, swap "70 untimely" → "40 where the 90-day clock is
  the operative ground (floor)" and keep 70 only as "coded untimely (mixed bucket)".

## Caveats (do not regress)
- `denial_reason_text` is capped at **1500 chars**; `no_nexus_only` means *no 90-day ground in the captured
  text*, **not** a proven mis-code of the full order. **40 is therefore a floor**, 70 a ceiling; the honest
  band is **40–~45**.
- The 2 keyword/LLM disagreements both vindicate the LLM read: **2110** (regex missed a truncated
  "deadline" — order does state the clock as a "second basis", so it IS 90-day) and **3031** (regex caught
  the 90-day rule quoted only as footnote *context* — operative ground is form/manner, so NOT 90-day).
