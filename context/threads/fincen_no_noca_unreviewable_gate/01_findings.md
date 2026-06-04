# Findings — fincen_no_noca_unreviewable_gate

**Headline:** FinCEN's discretionary Notice-of-Covered-Action gate + a "monitor it yourself" rule make a meritorious AML tip that never becomes a NoCA functionally unreviewable — no peer program leaves the existence of a reviewable decision to pure upstream discretion.

---

## Comment: The unreviewable Notice-of-Covered-Action gate (31 CFR 1010.930(d)(1) + (g); §IV RFC #11)

**(1) The specific NPRM problem.** The proposed rule builds a closed loop in which judicial review is reachable only through a door FinCEN alone decides to open:

- **Review requires a final determination.** Proposed §1010.930(g)(1) [PDF p.102, verbatim]: "Any final determination made under this part, except the determination of the amount of an award ... *may be appealed to the appropriate Court of Appeals* ... not more than thirty (30) calendar days after the determination is issued by FinCEN." There is no provision to appeal a *non*-determination or to compel one.
- **A final determination presupposes a posted NoCA.** The entire adjudication/application track starts only at NoCA publication: the application clock is "no later than ninety (90) calendar days after the relevant notice of covered action was first published" (§1010.930(d)(1), PDF p.94-95). The appeal record itself (§1010.930(g)(2)(i), PDF p.102) is built around "The public notice of covered action, which may be published on a Department of the Treasury website, **if applicable**" — "may"/"if applicable," i.e., conditional, not guaranteed.
- **Posting the NoCA is wholly discretionary.** §1010.930 §III.D.1 preamble [PDF p.29, verbatim]: "Whether a judicial or administrative action is a covered action, and thus whether *a notice of a covered action should be published, shall be at FinCEN's discretion.*" Codified (g)(1) confirms it: "Any determination made under this part, including whether, to whom, or in what amount to make awards, shall be at FinCEN's discretion."
- **The charging decision is carved out of appeal.** §III.G [PDF p.46, verbatim]: "decisions regarding the investigation or prosecution of allegations ... are at the discretion of Treasury or DOJ. Such decisions are not considered determinations or dispositions under this part and are not appealable by whistleblowers."
- **The WB must self-monitor with no notice duty.** §III.D.1 [PDF p.29-30, verbatim]: "whistleblowers would bear *complete responsibility for monitoring* for whether and when a relevant notice of covered action has been published. Accordingly, *Treasury and DOJ are not required to contact whistleblowers directly* to alert them to the publication of notices of covered actions."

Chain it: no NoCA → no application window → no determination → nothing to appeal. A meritorious tip FinCEN declines to convert into a NoCA is **unreviewable upstream**. This is distinct from (and prior to) the unappealable-*amount* carve-out — it is discretion over whether any reviewable decision exists at all. (The non-posting is downstream of an enforcement/charging decision presumptively unreviewable under *Heckler v. Chaney* / 5 U.S.C. 701(a)(2), with no "meaningful standards" to apply — hence "**functionally** unreviewable," the precise qualifier.)

**(2) Harm mechanism.** Two failure modes are invisible by design: (a) FinCEN never posts a NoCA on a matter a WB's tip arguably drove; (b) a NoCA posts but the self-monitoring WB never learns of it and blows the 90/180-day clock. Both produce zero reviewable record. This falls hardest on **pro se / low-income WBs** without counsel watching Treasury's site daily — exactly the population FinCEN's own §VI analysis (PDF p.58) describes as "individuals who consider themselves unable to do so without assistance."

**(3) Data + evidence (descriptive; honest denominators).**
- *FinCEN's own conversion figure (PDF p.58, printed 16352):* "the individuals who submitted approximately *three (3) percent* of original tips later submitted an application for an award" — while "approximately *sixty-one (61) percent* of tips submitted are subsequently supplemented ... supplemented twice." Tipsters engage heavily, yet ~97% never file a WB-APP. Honest caveat: FinCEN does **not** decompose that 3% into (a) no qualifying covered action vs. (b) NoCA-posted-but-WB-never-applied vs. (c) merit failure, and it is drawn from a forecast-laden table series. So 3% is an **upper-bound symptom** of access loss, not a measured "no-NoCA loss rate." The design point stands regardless: the discretionary-gate + self-monitoring structure makes the (b) pathway invisible and unreviewable.
- *Cross-program comparator — reviewability-by-default (frozen wb.db, read-only, descriptive):* Every peer claimant gets a written determination. **SEC: 1,162 claimants (338 awarded / 798 denied / 10 barred / 16 NULL) across 1,011 posted orders, FY2012-2026.** Denials are reasoned and categorized (no_nexus 530, original_information_failed 133, untimely 70, voluntary_failed 9, frivolous_bar 5, 51 uncategorized) — a reasoned, appealable denial, not silence. **CFTC: 507 claimants (72 awarded / 422 denied / 13 mixed) across 148 orders.** Net: **1,669 SEC+CFTC claimants each received an appealable determination.** FinCEN's analogous "declined-NoCA" population produces no determination — invisible to this DB *and* to a reviewing court.

**(4) The superior fix (how peers already do it).** Add a low-bar mechanism for a WB whose original information arguably led to a covered action to request a **written, appealable covered-action / no-covered-action determination**:
- (a) **Affirmative notice:** require FinCEN to notify a WB who filed a Form TCR when a NoCA tied to substantially their facts posts — killing the pure self-monitoring rule. SEC/CFTC's post-action posting + WB-application pairing already presumes findability (Rule 21F-10).
- (b) **A reviewable disposition on a declined matter:** when FinCEN declines to treat a resolved matter as a covered action, give the tipster a written reason on request — analogous to SEC's reasoned, appealable denial orders.
- (c) **Actual-notice tolling:** add good-cause/excusable-neglect tolling to the 90/180-day window keyed to *actual* notice (currently absent). At minimum, define what "first published" notice the monitoring burden must satisfy.

## Comparator throughline

**NPRM design** (NoCA posting discretionary; review requires a posted-NoCA-derived final determination; WB self-monitors with no notice duty) ↔ **existing-program design** (SEC/CFTC post NoCAs after qualifying actions — **mandatorily**, on an objective >$1M trigger, 17 CFR 240.21F-10(a) / 17 CFR 165.7 — and issue per-claimant written orders appealable to a Court of Appeals within 30 days under 15 U.S.C. 78u-6(f)) ↔ **outcomes** (1,669 SEC+CFTC claimants each got an appealable determination in wb.db; FinCEN's declined-NoCA population gets none). *Honest contrast:* SEC's NoCA posting is triggered by a covered *action* >$1M, not an unconditional duty to post on any tip — so the clean contrast is **mandatory objective trigger vs. discretionary gate**: once SEC/CFTC act, a denial is an appealable order, whereas FinCEN's threshold "is this a covered action / post a NoCA?" is itself discretionary and unreviewable. Peers do **not** leave the existence of a reviewable decision to pure upstream discretion.

## Honesty / scope

Structural/design argument. wb.db contains **no** FinCEN rows and no NoCA/conversion fields — there is no FinCEN claimant population to count; the 3% is FinCEN's own aggregate (forecast-laden, undecomposed), not a measured no-NoCA rate; SEC/CFTC counts are descriptive cross-program contrasts, not causal proof that notice changes outcomes. No fabricated cites: CFR = 31 CFR 1010.930; no $300M FinCEN cap (that's SEC's); the prior draft's "RFC #14" for a no-NoCA contest was fabricated and is **not** cited — this maps to §IV RFC #11 + the catch-all.

---

## Adversarial review

Four claims stress-tested against the strongest counterarguments. Verdicts and adopted reframes:

### Claim A — "Posting a NoCA is wholly at FinCEN's discretion, making a non-posted-NoCA tip effectively unreviewable upstream."
**Verdict: WEAKENED → reframed (survives in substance).**
- **Refutation that landed:** The *citation* was wrong. The verbatim discretion quote ("...shall be at FinCEN's discretion") is real but lives in the **§III.D.1 preamble (p.29)**, not in codified **(d)(1)** (p.94-95), which is purely a 90/180-day timing rule with zero discretion language. A FinCEN drafter could fairly say "the subsection you cite says no such thing."
- **Why it survives:** The discretion-over-the-gate IS in the binding text — at **(g)(1)** ("Any determination ... shall be at FinCEN's discretion") and **(g)(2)(i)** (the NoCA "which **may be published** ... **if applicable**" — permissive, not a duty).
- **Reframe adopted:** Re-anchored the load-bearing cite from (d)(1) to **(g)(1) + (g)(2)(i)**, with the §III.D.1 p.29 preamble as supporting gloss. This is now reflected in both `00_problem.md` and the comment above. (Citing only (d)(1) was the single technicality FinCEN could dismiss on.)

### Claim B — "Review under (g)(1) requires a 'final determination,' which presupposes a posted NoCA; a meritorious tip that never yields a NoCA is functionally unreviewable."
**Verdict: SURVIVES (strengthened).**
- Tested four refutations, all failed: (A) Is a no-NoCA tip itself an appealable "determination"? No — the primary statute 31 U.S.C. 5323(f)(1)-(2)(A) and codified (g)(1) make only an *award* determination appealable. (B) Is the non-posting separately appealable? No — §III.G (p.46) says charging decisions "are not considered determinations or dispositions ... and are not appealable by whistleblowers." (C) Could APA district-court review rescue it? Almost certainly not — *Heckler v. Chaney* / 5 U.S.C. 701(a)(2), no "law to apply." (D) Page cites confirmed accurate.
- **Reframe adopted:** Keep "**functionally** unreviewable" (not "legally barred") — that qualifier is doing real work and is defensible. Preserve the (g)(2)(i) "may/if applicable" hedge as *reinforcing* (not undermining) the no-guarantee point.

### Claim C — "FinCEN's own reg analysis reports ~3% tip→application conversion, ~61% supplemented — an upper-bound symptom, not a measured no-NoCA loss rate."
**Verdict: SURVIVES.**
- Quotes confirmed verbatim (p.58, printed 16352). The strongest refutation — that 3% is fully explained by ordinary merit failure — does **not** refute, because the claim pre-concedes non-decomposition and rests its weight on the *structural* unreviewability, not on 3% as a measured rate.
- **One soft spot absorbed (reframe adopted):** "blends historical + forecast years" is an inference; the 3% sentence is hedged to "the period in which cases were resolved" (reads backward-looking). Softened to "drawn from a **forecast-laden table series**, not a clean observed rate" — reflected in `00_problem.md` and the comment.

### Claim D — "Peer programs issue a reviewable per-claimant determination by default: 1,162 SEC (798 denied, categorized) + 507 CFTC, each appealable — descriptive contrast."
**Verdict: SURVIVES.**
- Refutation "SEC/CFTC posting is also conditional" REFUTED by primary sources: 17 CFR 240.21F-10(a) ("**will cause to be published**") and 17 CFR 165.7 ("the Commission **will publish**") are **mandatory**, triggered by an objective >$1M action; FinCEN's gate is "**shall be at FinCEN's discretion**." DB counts independently reproduced read-only (SEC 798 den/338 aw/10 barred/16 NULL = 1,162 over 1,011 orders; CFTC 422 den/13 mixed/72 aw = 507 over 148 orders).
- **Reframe adopted (minor weakening absorbed):** The clean contrast is **mandatory objective trigger vs. discretionary gate** for the *reviewable gate* — NOT "peers adjudicate every tip" (they post only after an enforcement action; CFTC §165.7 even says "may issue a Proposed Final Disposition" for non-qualifying applications). The distinctive FinCEN harm is discretion over whether to *characterize/post* a qualifying covered action. This framing is now in `00_problem.md` and the comment.

### FP risks (recorded)
1. **Overstating 3% as a no-NoCA loss rate** — mitigated; framed as undecomposed, forecast-laden upper-bound symptom with alternative causes stated.
2. **Implying SEC posts a NoCA on every tip** — corrected; states the cleaner post-action / mandatory-trigger contrast explicitly.
3. **Treating descriptive SEC/CFTC counts as causal** — flagged descriptive throughout.
4. **Conflating with the unappealable-amount carve-out** — explicitly distinguished as an upstream gate-existence issue (separate thread).
- No fabricated cites (31 CFR 1010.930 only; no $300M FinCEN cap; no fabricated RFC #14 — maps to RFC #11).
