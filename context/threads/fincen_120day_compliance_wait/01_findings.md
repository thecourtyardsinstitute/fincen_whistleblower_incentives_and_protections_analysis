# Comment: 31 CFR 1010.930(c)(5)(iii) — the 120-day insider wait should be an enabling exception, not a flat eligibility gate (§IV RFC #4)

**Headline:** FinCEN's flat 120-day insider wait (§1010.930(c)(5)(iii)) is harsher than the existing SEC analog; recast it as SEC's exception-with-carve-outs and waive it for sanctions/terrorist-financing tips where delay enables fund flight.

---

## (1) The specific NPRM problem

Proposed **31 CFR 1010.930(c)(5)(iii)** (codified text at NPRM PDF p.92 / 91 FR 16377–78; discussion p.24–25 / 16335–36) makes a whistleblower **wait at least 120 calendar days after *obtaining* the information** before reporting to FinCEN, on pain of ineligibility, if she is **(A)** an officer, director, trustee, or partner — or someone who learned the information through the entity's processes for identifying/reporting/addressing violations — or **(B)** an employee whose principal duties involve **audit or compliance** (or a person at a retained audit/compliance firm).

The codified paragraph **ends at (A)/(B) with no proviso** — the next paragraph is (iv) "Other bases for ineligibility." There is **no injury, no impede-investigation, and no already-reported escape valve** in the rule text. It is a hard eligibility gate. FinCEN's own **RFC #4 (§IV, PDF p.47)** concedes the gap, asking whether these categories should ever be eligible *without* the wait "when needed to prevent injury / impeding."

## (2) Why it harms the program objective (mechanism)

The clock runs from when the insider **obtained** the information, not from when she reported internally. So the rule **hands a concealing institution a guaranteed four-month head start** during which it can retaliate against the reporter and, uniquely to FinCEN's covered statutes, **move money**. FinCEN's covered statutes are BSA / **IEEPA** / **TWEA** / **Kingpin** (§1010.930(a)(4)). In sanctions and terrorist-financing matters the harm of delay is not a stale securities-fraud trail — it is **asset dissipation and fund flight**: a 120-day mandatory pause is a 120-day window to wire designated-party funds out of reach. The gate targets exactly the people best positioned to see and stop that — internal audit/compliance staff and senior insiders — and tells them to sit on it.

*(This fund-flight mechanism is a logical/legal argument from FinCEN's covered statutes, NOT a DB-measured outcome — framed as design reasoning, not data.)*

## (3) Data + evidence (descriptive; honest denominators)

From the frozen comparative DB (`sec_claimants`, N=1,162: 338 awarded / 798 denied / 10 barred / 16 NULL outcome), SEC practice shows the contrast the FinCEN gate ignores:

- **No flat 120-day insider WAIT exists in SEC practice, and no categorical insider BAR.** All **10 "barred" claimants (~0.86%)** are `frivolous_bar` under Rule 21F-8(e) (repeat frivolous filings) — **0 of 1,162** are barred for being an officer/compliance/audit person who "reported too soon." Total `frivolous_bar` = 15 (10 barred + 5 denied). The denial taxonomy (no_nexus 530, original_information_failed 133, untimely 70, frivolous_bar 15, voluntary_failed 9, NULL 405) has **no insider/status-WAIT category**. SEC's "untimely" maps to the 90-day WB-APP filing deadline (21F-10), not a 120-day insider exclusion.
  - *Precision (per adversarial review):* SEC is **not** insider-status-blind. It applies a status **exclusion** under 21F-4(b)(4)(iii); a manual text scan found ~5 denials invoking that exclusion family (e.g., claimants 2128, 2434, 2435 citing (b)(4)(ii)/(iii) compliance/internal-audit exclusion, usually stacked as a secondary ground). What SEC **lacks** is FinCEN's flat 120-day WAIT — its exclusion carries **escape valves** (imminent-harm, impede-investigation) letting an at-risk insider report Day 1, and routes the rest to discretionary award factors.

- **The targeted populations appear in award orders and get paid.** Among 338 awardees, the order text **discussed** the internal-compliance factor for **93 (27.5%)**, the unreasonable-delay factor for **149 (44.1%)**, culpability for **146 (43.2%)**, and all three for **83 (24.6%)**.
  - **CRITICAL CAVEAT (per adversarial review — verdict: weakened):** these `factor_*_present` flags fire on the order's **verbatim recital of the seven 21F-6 factors** ("(4) participation in internal compliance systems; (5) culpability; (6) unreasonable reporting delay…"), **not** on an applied finding that the claimant was an insider, was culpable, or delayed. Decisive: of the 93 ic-present awardees, 83 have ic+culpability+delay co-firing together (the signature of a criteria-list recital), and 16 have NULL factor text yet the flag set. **Do NOT read "~a quarter of SEC awardees were culpable, delayed insiders who got paid" as a measured fact** — the numbers measure "the order recited the 21F-6 factor list." The *qualitative* point survives (insiders/internal-reporters are eligible and paid; see named orders below), but the *rate statistic* is demoted to corroboration and should not be cited as a clean participation census.

**Qualitative corroboration from named SEC orders** (verbatim, [redacted] = WB-protective redaction):
- **Final Order Release No. 105154** (File 2026-7; claimant_id 1994, awarded): fn 12 — *"Claimant 1 satisfies the 120-day exception under Exchange Act Rule 21F-4(b)(4)(v)(C) because Claimant 1 reported to the Commission more than 120 days after reporting concerns internally."* The 120 days **credited** the insider's earlier internal report and **preserved** eligibility. The same order paid *"a senior employee responsible for all [redacted] … violations"* who *"unreasonably and substantially delayed in reporting to the Commission"* — delay **reduced the percentage**, it did not **bar** the claim.
- **Order 34-104139** (claimant_id 2047, awarded): SEC describes *"the inclusion of participation in internal compliance programs as a positive factor,"* and warns the contrary would *"undermine the Commission's policies … by discouraging internal reporting and creating a loophole for future whistleblower retaliation."*

*Honest denominators / caveat:* factor flags record whether the order's reasoning **discussed/recited** a factor, not its dollar impact; `denial_category` is NULL for 405 rows so the denial taxonomy is a **floor**; the status-exclusion count (~5) is a floor from a text scan over OCR-noisy text, not a census; matched rows were read by hand. This is **descriptive cross-program contrast, not causal** — but the structural contrast is unambiguous and rests on verbatim regulatory text, not the DB.

## (4) The specific superior fix (comparator throughline)

**Import SEC's structure.** SEC's analog (17 CFR 240.21F-4(b)(4)(iii)) presumptively excludes officer/director/compliance/audit information — but **(b)(4)(v) restores eligibility via three *alternative* exceptions** (verbatim-verified against the primary CFR via Cornell LII):
- **(A)** reasonable basis that disclosure *"is necessary to prevent the relevant entity from engaging in conduct that is likely to cause **substantial injury** to the financial interest or property of the entity or investors"*;
- **(B)** reasonable basis that the entity *"is engaging in conduct that will **impede an investigation** of the misconduct"*;
- **(C)** *"at least **120 days** have elapsed since you provided the information to the relevant entity's audit committee, chief legal officer, chief compliance officer … or your supervisor"* (or since receipt where the entity was already aware).

The 120-day is **one disjunctive route back to eligibility, running from internal reporting** — not a flat wait running from when the insider learned the facts. An SEC compliance officer facing imminent fund movement can report **Day 1** under (v)(A). The identically-situated FinCEN whistleblower must wait the full 120 days.

*Honest structural note (per adversarial review):* SEC's **baseline** for this population is categorical exclusion, and the 120-day is an **exit**; FinCEN's baseline is eligible-but-must-wait. So FinCEN is nominally **more permissive at baseline** — the "FinCEN is harsher" conclusion rests on the **EXITS**: SEC offers three (two immediate); FinCEN offers **zero**. Frame the comment around the missing exits, not baseline severity.

**Recommended amendment to 1010.930(c)(5)(iii):**
1. **Recast the wait as an enabling exception**, not a gate: an (A)/(B) insider is eligible if **any** of three conditions is met — mirroring SEC (v)(A)/(B)/(C): (i) reasonable basis that reporting is necessary to prevent **substantial injury / imminent harm**; (ii) reasonable basis the entity will **impede an investigation** or is acting in **bad faith** (e.g., not acting on the internal report); or (iii) 120 days have elapsed **since internal reporting** (run the clock from the internal report, as SEC does, not from obtaining the information).
2. **Waive the wait entirely for IEEPA/TWEA/Kingpin (sanctions/terrorist-financing) tips**, where the 120-day delay uniquely enables fund flight and asset dissipation — a harm SEC's securities context does not face and the flat gate does not weigh.

This is precisely the structure **RFC #4 invites**, and it preserves FinCEN's stated rationale (giving strong internal programs first crack) for the ordinary case while closing the gate's national-security failure mode.

---

## Adversarial review

Four refutable claims were stress-tested against primary sources (NPRM PDF + 17 CFR 240.21F-4 via Cornell LII) and the frozen DB (read-only). Verdicts and adopted reframes:

### Claim 1 — FinCEN (c)(5)(iii) has NO injury/impede/already-reported exception; it is a flat eligibility gate vs. SEC's three-exception structure. **VERDICT: SURVIVES.**
- **Verified both halves.** FinCEN: NPRM PDF p.92 — paragraph (iii) ends at (A)/(B) with no proviso; p.93 opens at "(iv) Other bases for ineligibility." No escape valve in codified text; RFC #4 confirms by asking whether exceptions *should* be added. SEC: Cornell LII confirms (b)(4)(v) provides exactly three exceptions (A) injury / (B) impede / (C) 120-days-since-internal-report, framed as "Exceptions" restoring "original information," plus (b)(4)(vi) derivative carve-out.
- **Refutations defeated:** no softening exception lives in (b)(2)/(c)(2)/(c)(4)(iii); discussion text adds no exception the codified text omits; the three-exception count is primary-source-confirmed.
- **Reframe adopted:** none needed; precision note that the two 120-day constructs are different objects (the claim as worded does not conflate them). DB role is corroborating-only; the claim rests on dispositive regulatory text.

### Claim 2 — 0/1,162 SEC claimants barred for insider/compliance/audit status; only categorical bars (10, ~0.86%) are frivolous-application bars under 21F-8(e). **VERDICT: WEAKENED (literal headline survives; surrounding framing overstated).**
- **Survives literally:** verified in wb.db — 338/798/10/16; all 10 barred = `frivolous_bar`; `frivolous_bar` total 15. Every "120 day"/"120-day" denial-text hit and officer/audit hit read by hand — none is a status-based BAR.
- **Breaks where framing said "SEC has no categorical insider treatment":** SEC DOES apply a status **exclusion** (21F-4(b)(4)(iii)); ~5 denials invoke it (claimants 2128, 2434, 2435), usually as a secondary ground.
- **Reframe adopted:** dropped the absolute "SEC is insider-blind." Comment now says: SEC has **no flat 120-day eligibility WAIT** — it screens compliance/audit insiders via a status exclusion **that carries imminent-harm and impede-investigation escape valves** and routes the rest to discretionary factors; FinCEN (c)(5)(iii) has **neither escape valve**. Sharper contrast, survives. (Caveat: NULL `denial_category` for 405 rows → exclusion count is a floor.)

### Claim 3 — Insiders/compliance/delayed reporters are a large PAID share: 93/149/83 of 338 awardees, paid via 21F-6 factors not barred. **VERDICT: WEAKENED (quantitative prong is an extraction artifact).**
- **DB counts replicate exactly** (93/149/146/86/83), BUT reading `factor_section_text` shows the flags fire on the **boilerplate recital of the seven 21F-6 factors**, not applied findings: of 93 ic-awardees, 0 have any internal-compliance mention beyond the enumeration sentence; 16 have NULL text yet flag set; 83/93 have ic+culpability+delay co-firing (criteria-list signature). Even claimant 2098, which substantively applies *delay*, has internal_compliance/culpability only in the recital.
- **Reframe adopted:** **DROP / sharply re-caveat** the "large PAID share / 83 worst-case" statistic — it conflates factor-list recital with applied findings. The structural/comparator backbone (Claims 1 & 4) and the qualitative named-order evidence carry the argument. To rescue a participation rate, an LLM re-extraction distinguishing "recited" vs "applied" would be required (logged as a follow-on).

### Claim 4 — SEC's 120-day (21F-4(b)(4)(v)(C)) runs from INTERNAL reporting and is one of three alternative routes; FinCEN's runs from OBTAINING info and is mandatory. **VERDICT: SURVIVES.**
- **Verified both sides.** FinCEN (NPRM PDF p.92): "must wait … after obtaining information … to be eligible" — mandatory, clock-from-obtaining, ends at (A)/(B). SEC (Cornell LII): (b)(4)(v) "Exceptions … shall not apply if:" (A) OR (B) OR (C) 120-days-since-internal-report — disjunctive, trigger is internal reporting.
- **Precision refinements (sharpen, not refute):** (a) SEC's (v)(C) has a secondary trigger — "or since you received the information, if you received it under circumstances indicating that [the entity] was already aware" — so phrase SEC's as "from internal reporting (or receipt where the entity already knew)" to be airtight; (b) state the baseline asymmetry honestly (SEC excludes-then-exits; FinCEN eligible-but-waits) and frame "harsher" around the missing exits.

**Net for the comment:** the **structural/comparator backbone (Claims 1 & 4) survives on dispositive regulatory text** and is load-bearing. The DB contributes (i) a verified absence (0/1,162 insider-status bars; 10 frivolous bars) and (ii) qualitative named-order corroboration that insiders/internal-reporters are eligible and paid. The participation **rate** statistic (Claim 3) is demoted to qualitative corroboration. SEC CFR text is from the Cornell LII mirror.
