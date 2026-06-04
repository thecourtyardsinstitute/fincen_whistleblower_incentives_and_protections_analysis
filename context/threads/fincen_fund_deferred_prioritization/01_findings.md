# Findings — Financial Integrity Fund: deferred payment & undisclosed prioritization

**Thread:** fincen_fund_deferred_prioritization · **CFR:** 31 CFR 1010.930(e)(5) + (e)(2) · **RFC vehicle:** §IV #11 + §VI.F
**Date:** 2026-05-29 · **Posture:** descriptive (cross-program contrast), design-anticipatory

> **Headline.** FinCEN's proposed §1010.930(e)(5) defers a whistleblower's payment to "when amounts become available" and
> prioritizes outstanding payments "at its discretion" with **no published ordering rule**. The dollars are statutorily
> guaranteed (the enabling statute, 31 U.S.C. 5323(b)(4), already carries SEC's $300M cap and SEC's shortfall-cure) — but
> the **timing and order** of payment among multiple awardees behind a single large action are unbounded and unreviewable.
> Fix the *rule*: write an objective FIFO-by-final-determination-date prioritization rule with a deferral-length cap, plus
> periodic Fund-balance / outstanding-obligation disclosure — mirroring the transparency CFTC's audited reports and SEC's
> annual reports already provide.

---

## (1) The specific NPRM problem (section/wording)

Proposed **§1010.930(e)(5) "Availability of funds"** (NPRM PDF p.99) makes a whistleblower award **"subject to amounts
available in FinCEN's 'Financial Integrity Fund'"**; if funds are insufficient, the whistleblower is paid **"when amounts
become available,"** and **FinCEN "prioritizes outstanding payments at its discretion."** Separately, **§1010.930(e)(2)**
requires the whistleblower, before payment, to sign — "in appropriate cases" — an **"advance or amortizing payment
agreement"** (PDF p.96), i.e., FinCEN itself anticipates installment payment when the Fund is short.

The rule text supplies **no prioritization rule** — ordering is purely discretionary and unpublished — and **no
deferral-length cap.** (Anchored to `nprm_section_index.md` §1010.930(e)(5)/(e)(2).)

**Precision (post-verification, load-bearing).** The cap and shortfall-cure are NOT absent — they live *upstream* in the
**statute**, not the rule. **31 U.S.C. 5323(b)(4)(A)** deposits sanctions "unless the balance of the Fund ... exceeds
**$300,000,000**" (Cornell LII, verbatim) — identical to SEC's §78u-6(g)(3)(A). **31 U.S.C. 5323(b)(4)(B)** is an explicit
shortfall-cure: where deposits are insufficient to satisfy an award, "there shall be deposited ... an amount equal to the
**unsatisfied portion of the award** from any monetary sanction collected ... in the covered judicial or administrative
action on which the award is based" — a verbatim analog of SEC's §78u-6(g)(3)(B). So the contestable surface is precisely
and only the **RULE's unpublished, discretionary payment prioritization**, not a missing cap or cure.

---

## (2) Why it harms whistleblowers / the program objective (mechanism)

The statutory shortfall-cure guarantees the *amount* eventually owed; it does **not** guarantee *timing* or *order*. When
collections lag or a large ("mega-action") award outstrips current Fund cash, multiple eligible whistleblowers queue, and
(e)(5) gives FinCEN **unwritten, discretionary control over the queue** with no deferral-length bound. Eligible
whistleblowers can therefore be paid **years later, in installments (e)(2), in an order they cannot see or predict.**

Payment-timing uncertainty erodes the credibility of the 10-30% bounty — the core incentive of the program — and
**disproportionately harms non-wealthy, unrepresented whistleblowers** who cannot finance a multi-year, opaque wait. The
design gap is **not** deposit adequacy or a cap (the statute handles those) — it is the **absence of an objective,
published ordering rule and any deferral-length cap** in the rule.

---

## (3) Data + evidence (descriptive; honest denominators)

### Cautionary comparator — CFTC's capped Customer Protection Fund (CPF). All PRIMARY-source verified.
> **Corrected role of this comparator (do not overstate):** CFTC's distress flows from its $100M cap being **LOWER** than
> FinCEN's $300M. FinCEN's higher cap + shortfall-cure make it **better-positioned than CFTC on dollars.** This evidence
> therefore supports only the narrow, descriptive point that **deferred, cross-year, queued whistleblower payment is a
> real, observed failure mode** — it does NOT show "FinCEN is exposed like CFTC."

- **The $100,000,000 deposit trigger is STILL operative** — 7 U.S.C. 26(g)(3)(A), Cornell LII, verbatim: deposits
  "unless the balance of the Fund at the time the monetary judgment is collected exceeds **$100,000,000**." The $300M raise
  (S.2500, CFTC Whistleblower Fund Improvement Act of 2023) **was never enacted** — it died with the 118th Congress
  (ended 2025-01-03); the program survived FY2025 only on emergency continuing-resolution extensions through 9/30/2025.
- **CFTC FY2025 AFR (audited), verbatim:** "No eligible collections were transferred into the Fund during FY 2025 because
  the available balance of the Fund did not fall below $100,000,000." The cap blocks refills.
- **CFTC CPF fund-level statement (audited, as of 9/30/2025) — cite as the AFR Note 12 *dedicated-collections* fund
  statement (NOT "the Balance Sheet"):** TOTAL ASSETS **$260,546,777**; Liability for Whistleblower Awards (Note 8)
  **$399,675,304**; Total Net Position **−$142,331,082** (negative); beginning Cumulative Results of Operations
  $216,716,950. ⚠ The entity-wide Balance Sheet (AFR p.35) shows a *positive* +$56.3M net — do NOT conflate; the
  −$142.3M is the CPF segment, the correct unit for a whistleblower-fund argument. Per Note 8, the $399.7M is a **booked
  liability for awards already formally notified** (not speculative — wholly-speculative future claims are separately
  disclosed at "$0 to $997,651,224" and are NOT in the $399.7M), and the deficit is partly a **timing/funding-mismatch
  artifact**: sanctions "collected in a prior year and subsequently swept by Treasury" are "paid as future collections
  become available." That is the cap working the wrong way — and it is precisely the deferred-payment dynamic FinCEN's
  (e)(5) leaves to discretion.
- **Award collapse FY2024 → FY2025:** FY2024 = "granted **15 applications totaling over $42 million**" (FY24 CPF Report to
  Congress, verbatim); FY2025 = "issued **two award orders granting three applications**. The awards totaled **about $5
  million**" (FY2025 AFR, verbatim). Intake stayed strong (AFR verbatim): "received **1,697 Form TCRs** ... and **203 Form
  WB-APPs**." FY2025 disbursed **$14,347,545** = $4,618,643 new + **$9,728,902 carried over from FY2024 accounts payable**
  (AFR verbatim) — deferred payment literally spilling across fiscal years. *("Fewest since 2016" is a secondary
  characterization — Whistleblower Partners LLP / whistleblowersblog.org — not audited-AFR language; attribute it as such.)*
- **Our DB (descriptive cross-check, not the source of fund dollars):** `cftc_orders` award-determination docs/FY =
  2024:7, 2025:1 — confirms the *direction* of the drop. The DB counts only JSON `results='Granted'` order *documents*
  (excludes `mixed`/application-level), so it **undercounts** grants vs the annual reports — use the reports for counts.
  Claimant outcomes n=507: 72 awarded / 422 denied / 13 mixed. `cftc_orders.sanctions_collected` fill = **2/148** → the
  frozen DB **cannot** quantify Fund dollars; all fund facts come from the AFR/statute.

### Stable comparator — SEC Investor Protection Fund (PRIMARY-source verified)
- **15 U.S.C. 78u-6(g)(3)(A)(i):** deposits "unless the balance of the Fund ... exceeds **$300,000,000**." **(g)(3)(B)** is
  the explicit shortfall-cure (verbatim analog of FinCEN's 5323(b)(4)(B) and CFTC's 26(g)(3)(B)). SEC paid **>$60M to
  whistleblowers in FY2025** (secondary: Phillips & Cohen) with no funding-crisis CR scramble.
- **Corrected comparison:** SEC's $300M cap **equals** FinCEN's $300M cap; SEC's (g)(3)(B) cure **equals** FinCEN's
  (b)(4)(B) cure. SEC is NOT out-featuring FinCEN on dollars. SEC's relevant *distinctive* for this comment is its
  **annual-report transparency** of fund balance and payouts — which, with CFTC's audited reporting, is the disclosure
  model for the fix.

### Throughline (NPRM design ↔ existing-program design ↔ outcomes)
The cap + shortfall-cure (a shared Dodd-Frank / AML Act design) guarantee the *dollar* across SEC, CFTC, and FinCEN. What
differs is **transparency and the ordering rule for deferred payment.** CFTC's audited reports expose a −$142.3M CPF net
position and $9.7M of payment spilling across fiscal years — i.e., deferral is real and observable. SEC's annual reports
show steady payouts. **FinCEN's (e)(5) keeps the same statutory dollar guarantee but adds an unpublished, discretionary
queue and no disclosure** — so it inherits the *timing* risk every Dodd-Frank-style fund faces, without the *rule* that
makes deferral fair and the *disclosure* that makes it monitorable.

---

## (4) Specific superior fix (tied to existing-program design)

1. **Write a prioritization RULE into §1010.930(e)(5).** Replace "FinCEN prioritizes outstanding payments at its
   discretion" with an objective ordering — **FIFO by final-determination date**, with a **deferral-length cap** and
   anonymity-neutral hardship tie-breaks — so deferred whistleblowers know their place in the queue and the order is
   reviewable.
2. **Require periodic Fund-balance + outstanding-obligation disclosure.** Mirror the CFTC AFR transparency (which is the
   only reason the −$142.3M CPF net position and the $9.7M cross-year carryover are even visible) and the SEC annual-report
   payout disclosure, so whistleblowers and commenters can monitor whether the statutory cure is keeping pace and how long
   the deferral queue runs.
3. **Do NOT propose adding a cap or a shortfall-cure.** FinCEN's enabling statute (31 U.S.C. 5323(b)(4)(A)/(B)) already
   carries both, matching SEC. Proposing them would be redundant and would signal the comment did not read the statute.

---

## Honest framing
**Descriptive, not causal.** CFTC's FY2025 award collapse *co-occurs* with funding volatility; we do **not** claim the
$100M cap caused it (intake stayed high; staffing/processing also contribute). CFTC is a cautionary comparator, not a
controlled experiment — and its cap is *lower* than FinCEN's, so it shows deferred/queued payment is a real failure mode,
not that FinCEN faces the same dollar exposure. FinCEN's Fund is new and untested — there is no FinCEN payout history — so
this is a **design-anticipatory** argument: write the ordering rule and the disclosure before the first mega-action puts
multiple whistleblowers in an invisible, unbounded queue.

---

## Verification of load-bearing claims (sourcing precision)

**Claim 1 — CFTC's $100M deposit trigger (7 U.S.C. 26(g)(3)(A)) is STILL operative and was NOT raised to $300M; S.2500
unenacted (died 118th Congress).** → **HOLDS.** All three sub-claims verified against primary/multiple
sources. (a) Cornell LII current text returns verbatim "$100,000,000," current not stale. (b) GovTrack + congress.gov
confirm S.2500 was a 118th-Congress bill (Grassley, 2023-24); the 118th ended 2025-01-03, clearing unpassed legislation.
(c) Multiple whistleblower-bar sources confirm only TEMPORARY CR extensions passed (Dec 2024 CR → 3/14/2025; March 2025
CR → 9/30/2025); the permanent $300M raise remains an unmet campaign as of early 2026. Counter-angles (post-snapshot
amendment / 119th-Congress enactment / non-S.2500 vehicle) all failed. Used as the verified "cautionary tale" comparator.

**Claim 2 — CFTC CPF audited 9/30/2025 net position is NEGATIVE (−$142,331,082): $260.5M assets vs $399.7M WB-award
liability; obligations exceed assets while the cap blocks refills.** → **HOLDS (with sourcing precision).**
Note: the AFR's *entity-wide* Balance Sheet (p.35) shows TOTAL ASSETS $516,095,079 and a
*positive* +$56,294,992 net — so framing it as "the Balance Sheet" invites a bad-faith rebuttal. But the claim is scoped
to the CPF, and AFR **Note 12 ("Funds from Dedicated Collections," p.57)** confirms every figure verbatim
($260,546,777 assets / $399,675,304 WB-award liability / −$142,331,082 net / $216,716,950 beginning CRO). Note 8 confirms
the $399.7M is a **booked** liability for awards already notified (speculative claims separately disclosed at
"$0 to $997,651,224", excluded). Sourcing precision: (i) cite the figures explicitly as the **AFR Note 12 / Note 8 CPF
(dedicated-collections) fund statement, NOT "the Balance Sheet"**; (ii) note the −$142.3M is a deposit-rule **timing/
funding-mismatch artifact** ("collected in a prior year and subsequently swept by Treasury ... paid as future collections
become available"), not insolvency — which actually strengthens the deferred-payment argument.

**Claim 3 — CFTC award collapse FY2024 (15 apps/>$42M) → FY2025 (2 orders/3 apps/~$5M) while intake stayed strong (1,697
TCRs / 203 WB-APPs); FY2025 payouts $14.35M included $9.73M carried over from FY2024 accounts payable.** → **HOLDS.**
Every load-bearing figure verified verbatim against the audited PDFs: FY24 "15
applications totaling over $42 million"; FY25 "two award orders granting three applications ... about $5 million";
"1,697 Form TCRs ... 203 Form WB-APPs"; "$14,347,545 ... $4,618,643 ... $9,728,902 from accounts payable at the end of FY
2024." Note: "fewest since 2016" is a **secondary** characterization (Whistleblower Partners LLP /
whistleblowersblog.org), not audited-AFR text — attribute it to those reports, not the AFR. The "~$5M" (orders granted)
vs "$4.6M" (new-award cash) are two distinct, mutually consistent AFR figures, not a discrepancy.

**Claim 4 — SEC §78u-6(g)(3) has a HIGHER $300M ceiling AND an explicit (g)(3)(B) shortfall-cure; FinCEN's §1010.930(e)(5)
has NEITHER.** → **DOES NOT HOLD (on the two factual legs); a narrower concern remains.** Primary-source finding:
**31 U.S.C. 5323(b)(4)(A)** deposits "unless the balance of the Fund ... exceeds **$300,000,000**" — IDENTICAL to SEC, NOT
lower; and **31 U.S.C. 5323(b)(4)(B)** is a verbatim shortfall-cure analog of SEC's (g)(3)(B). FinCEN HAS both. (Confirmed
via Cornell LII 31/5323 and 15/78u-6; CFTC 7/26(g)(3)(B) shares the same cure — a Dodd-Frank/AML Act design, not
an SEC distinctive.) The error was conflating the RULE text (e)(5) — which only says "when amounts become available" +
discretion, because the cap/cure live upstream — with the PROGRAM. The defensible problem is narrower and lives entirely in the RULE —
**unpublished, discretionary prioritization with no written ordering rule** — so the distinctive *fix* is the
**prioritization rule + balance/obligation disclosure**, NOT a cap or cure. CFTC's pain stems from its $100M cap being
*lower* than FinCEN's $300M, which makes FinCEN better-positioned than CFTC and undercuts any "FinCEN is exposed like
CFTC" inference. This thread's framing is built around this finding.

### False-positive / internal-consistency risks carried forward
- **DO NOT** repeat the "FinCEN $300M cap is a fabrication / FinCEN lacks SEC's mechanism" line — the cap IS real (in the
  statute, 5323(b)(4)(A)) and equals SEC's; FinCEN also has the cure. The fix is the *rule*, not the cap/cure.
- **DO NOT** cite "$212.7M CPF balance as of 9/30/2025" — no audited line item matches; closest is the beginning CRO
  $216,716,950. Cite the audited 9/30/2025 figures ($260.5M / $399.7M / −$142.3M) as load-bearing.
- **DO NOT** quote "self-replenishing" as statutory text — it is a characterization of the cap-unless-above-ceiling rule +
  the (g)(3)(B)/(b)(4)(B) cure.
- **DO NOT** imply the $100M cap *caused* the CFTC FY2025 collapse — intake stayed high; processing/staffing confound.
- **DO NOT** source Fund dollars from the frozen DB — `sanctions_collected` 2/148; `cftc_orders` undercounts grants.

## Related design surfaces
- **Amortizing-agreement terms** — §1010.930(e)(2)'s "advance or amortizing payment agreement" has no disclosed
  terms (interest? max installment period? default remedy?); the NPRM concedes shortfalls will happen, so the installment
  terms themselves are a contestable, unspecified design surface — characterize against any SEC/CFTC installment practice.
- **Payment-timeliness disclosure** — broader transparency angle: no FinCEN NPRM provision requires publishing
  payment-latency or pending-liability stats; contrast with the CFTC AFR / SEC annual-report disclosure regimes as the
  model for an enforceable reporting requirement.
