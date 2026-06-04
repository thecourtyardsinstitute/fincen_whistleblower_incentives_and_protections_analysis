# Thread: fincen_no_noca_unreviewable_gate

**Type:** comment | **Status:** drafted
**NPRM:** FinCEN, "Whistleblower Incentives and Protections," 91 FR 16328 (deadline 2026-06-01)
**CFR hook:** 31 CFR 1010.930(d)(1) + (g) (load-bearing codified discretion = (g)(1) + (g)(2)(i)) | **RFC:** §IV #11

> Anchored to the verified `context/src/nprm_section_index.md` + NPRM PDF. CFR = 31 CFR 1010.930.

---

## Problem (NPRM design)

The proposed appeals architecture is gated on an unreviewable upstream-discretion
decision. Appeal under **(g)** presupposes a *final determination*, which
presupposes a *posted Notice of Covered Action (NoCA)*. Whether to post a NoCA is
**wholly FinCEN-discretionary**: the §III.D.1 preamble (PDF p.29) states "whether a
notice of a covered action should be published, **shall be at FinCEN's discretion**,"
and — decisively, in the *binding* text — codified **(g)(2)(i)** (PDF p.102)
describes the appeal record's NoCA as one "which **may be published** ... **if
applicable**" (permissive, not a duty). The §III.G discussion (PDF p.46) expressly
carves the upstream charging/investigation decision out of the appeals
architecture: such decisions "are not considered determinations or dispositions
under this part and **are not appealable by whistleblowers**." A whistleblower (WB)
whose original information arguably led to a covered action, but which FinCEN
declines to convert into a NoCA, therefore has **nothing reviewable** — and bears
"**complete responsibility**" to monitor for any NoCA that does post (no direct
notice from Treasury/DOJ; no good-cause tolling in the text).

> **Cite anchoring:** The discretion-over-the-gate is in
> the binding text at **(g)(1)** (discretion over "any determination") + **(g)(2)(i)**
> (permissive "may be published / if applicable"), with the §III.D.1 p.29 preamble
> quote as supporting gloss. **(d)(1)'s** codified text (p.94-95) is only the
> 90/180-day timing clock keyed to the NoCA "first published" date — it carries no
> discretion language. Citing only (d)(1) was the one technicality FinCEN could
> dismiss on; the comment leads with (g)(1)+(g)(2)(i).

## Harm (mechanism)

The gate closes the reviewable track two ways: (1) no NoCA posted → no Form WB-APP
track → no determination → nothing to appeal under (g)(1); (2) the charging
decision controlling whether a tip *ever* becomes a covered action is, by design,
outside the appeals architecture (§III.G, p.46). Layered on top is a
notice/monitoring burden that can cause even WBs whose tip *did* yield a NoCA to
miss the 90/180-day window. The harm falls hardest on **pro se / low-income WBs**
without counsel watching Treasury's site daily — the population FinCEN's own §VI
analysis (p.58) describes as "unable to do so without assistance." Net: meritorious
tipsters can be foreclosed from any individuated, written, reviewable decision —
the core procedural protection every peer program provides.

## Data / evidence (descriptive; honest denominators)

- **FinCEN's own reg analysis (PRIMARY, 91 FR 16328, printed p.16352 / PDF p.58):**
  individuals who submitted **~3%** of original tips later submitted an award
  application; **~61%** of tips are supplemented (avg twice). Honest framing: 3% is
  tip→APPLICATION conversion, NOT a denial rate and NOT proof of foregone merit;
  FinCEN does **not** decompose it (no qualifying action vs. NoCA-posted-but-never-
  applied vs. merit failure) and it is drawn from a forecast-laden table series, so
  it is an **upper-bound symptom** of access loss, not a measured "no-NoCA loss rate."
- **SEC contrast (frozen wb.db, read-only, descriptive):** 1,162 sec_claimants
  (338 awarded / **798 denied** / 10 barred / 16 NULL); 1,011 sec_orders, FY2012-2026.
  Denied claimants are documented in **written orders** carrying `denial_category`
  (no_nexus 530, original_information_failed 133, untimely 70, voluntary_failed 9,
  frivolous_bar 5; 51 NULL) — an individuated, reviewable artifact.
- **CFTC contrast (frozen wb.db, read-only, descriptive):** 507 cftc_claimants
  (72 awarded / 422 denied / 13 mixed); 148 cftc_orders. Again, a written order per
  claimant.
- **Net:** **1,669 SEC+CFTC claimants** in our DB each received an appealable
  determination. FinCEN's structure produces no analogous artifact for a tip that
  never becomes a NoCA — it would be invisible to this DB *and* to a reviewing court.
  Single/cross-program contrast, **NOT causal**.

## Fix (specific; mirrors a peer program)

Add a mechanism for a WB whose original information arguably led to a covered action
to **request a written, appealable covered-action / no-covered-action determination**:
(a) an **affirmative notice / registry duty** so WBs who filed a Form TCR are told
when a NoCA tied to substantially their facts posts (kills "complete responsibility
to monitor"); (b) a **written, minimally-reviewable explanation** when FinCEN
declines to treat a tip as a covered action; (c) a **good-cause / equitable-tolling**
exception on the 90/180-day windows keyed to *actual* notice (currently absent).
Comparator: SEC posts NoCAs **mandatorily** (17 CFR 240.21F-10(a), objective $1M
trigger) and issues a written Preliminary Determination → Final Order on denials
(21F-10(d),(f)), appealable to a Court of Appeals (Rule 21F-13; 15 U.S.C. 78u-6(f)).
CFTC parallels with a mandatory NoCA (17 CFR 165.7).

## Honest nuance (do not overclaim)

- The **in-range award amount is unappealable under BOTH** 15 U.S.C. 78u-6(f) and
  FinCEN (g)(1). That is **parity, not a SEC advantage** (and is a separate thread:
  `fincen_appealable_amount_carveout`). The SEC advantage here is *upstream*: a
  **mandatory** NoCA + a written denial determination reviewable on the whether/
  to-whom questions.
- The clean contrast is **mandatory objective trigger (peers) vs. discretionary gate
  (FinCEN)** — NOT "peers adjudicate every tip." SEC/CFTC post only *after* an
  enforcement action and do not issue merits orders on dead-end tips; CFTC §165.7 even
  uses "may issue a Proposed Final Disposition" for non-qualifying applications. The
  distinctive FinCEN harm is the discretion over whether to *characterize/post* a
  qualifying covered action at all.
- The frozen DB has **no FinCEN rows and no NoCA data**; it cannot quantify how many
  of the 97% non-applicants had merit. This is a **structural/design** argument backed
  by verbatim NPRM text + descriptive cross-program contrast.
- "Functionally unreviewable" (not "legally barred") is the deliberate, defensible
  qualifier: the non-posting is downstream of an enforcement/charging decision,
  presumptively unreviewable under *Heckler v. Chaney* / 5 U.S.C. 701(a)(2), and the
  rule supplies no "meaningful standards" cabining the discretion.

## Comparator throughline

NPRM design (discretionary non-posting + "not a determination, not appealable"
charging carve-out + complete-responsibility-to-monitor) ↔ existing-program design
(SEC/CFTC mandatory NoCA on an objective $1M trigger + written, appealable denial) ↔
outcomes (1,669 SEC+CFTC claimants each got a reviewable written determination;
FinCEN's gate yields nothing to review).

## STATUS

**FILING COPY DONE (2026-06-01): `02_no_noca_comment_FILING.md`.** Verification pass 2026-06-01: DB counts reproduced byte-for-byte (SEC 1,162 = 338/798/10/16, orders 1,011, denial_category as stated; CFTC 507 = 72/422/13, orders 148; total 1,669). Comparator primary-verified: SEC 17 CFR 240.21F-10(a) ("will cause to be published ... Notice of Covered Action" on objective >$1M trigger) + CFTC 17 CFR 165.7 ("will publish") = mandatory, confirming the discretionary-vs-mandatory contrast. Honesty preserved: 3% = tip->application (not denial rate); amount-unappealability is parity (separate thread); "functionally unreviewable" (Heckler), not legally barred.
>
> **DRAFTED (2026-05-29).** Load-bearing cite re-anchored from
(d)(1) to **(g)(1)+(g)(2)(i)**. DB counts
reproduced read-only and confirmed exactly (SEC 1,162 / 1,011; CFTC 507 / 148). No
fabricated cites. Related threads: `fincen_appealable_amount_carveout`,
`fincen_noca_findability`, `fincen_pro_se_access_gap`.

See `01_findings.md` for the comment + review record; `data/stats.json`
for the structured quant + anchor verifications.
