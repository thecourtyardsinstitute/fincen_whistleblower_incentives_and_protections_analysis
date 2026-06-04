# fincen_conviction_only_bar

**Type:** comment (partly ENDORSE) · **CFR:** 31 CFR 1010.930(c)(5)(i)(B) + (h) · **RFC:** §IV #5 · **Deadline:** 2026-06-01

## Problem (NPRM design)
FinCEN's culpable-whistleblower bar is **conviction-only**: under §1010.930(c)(5)(i)(B) a WB is ineligible only if "convicted of a related crime," and §1010.930(h) ("No amnesty") confirms a culpable-but-unconvicted insider may still report and **remain eligible**. Culpability otherwise survives as a discretionary award-**decrease** factor at §1010.930(e)(3)(iii)(D) ("FinCEN SHALL consider … culpability"). **RFC #5** (PDF p.48) invites broadening — asks whether the conviction-only bar is "too narrow" and whether **civil-liable** WBs should be barred and whether the culpability offsets are "enough."

Separately, FinCEN **added categorical exclusions beyond the statute** (31 U.S.C. 5323(c)(2)): §1010.930(c)(5)(i)(A) adds **Congress + SRO** members; §1010.930(c)(5)(ii) adds **foreign officials** ("not statutorily required, foreign-relations rationale"). (Verified nprm_section_index.md line 79, 83.)

## Position
(1) **ENDORSE** the conviction-only bar; **decline RFC #5's** invitation to add a civil-liability / "meaningful participation" categorical bar. (2) **NARROW** the FinCEN-added foreign-official and Congress/SRO categorical exclusions (or convert to discretionary decrease factors) — esp. for BSA/IEEPA/TWEA/Kingpin sanctions tips whose best-placed insiders are often foreign.

## Harm mechanism
A civil-liability bar converts culpable-but-unconvicted insiders from "paid less" to "ineligible." Those insiders are the people inside the laundering/evasion scheme — the highest-value AML/sanctions tips. A categorical foreign-official bar forecloses precisely the cross-border insiders that sanctions enforcement depends on, in direct tension with the program's national-security objective and with (a)(12)'s express extension of eligibility to non-U.S. natural persons.

## Data (descriptive, frozen wb.db, read-only — independently re-verified)
- **Categorical bars are vanishingly rare and never culpability-based.** SEC: 10/1,162 (0.86%) outcome=barred, **all 10 `frivolous_bar`** (Rule 21F-8(e) abuse-of-process), **zero** conviction/culpability bars. `denial_reason_text LIKE '%convict%'` → **0** rows across all 1,162. CFTC: 507 claimants, **0 barred**, 0 conviction mentions. Two programs, ~1,669 claimants, **0 conviction/culpability categorical exclusions** on record.
- **Culpability is a productive paid population treated as a discount, not a gate.** SEC factor_culpability_present on 156 rows: 146 awarded / 7 denied / 3 NULL. So culpability surfaces overwhelmingly among the **paid**; the 7 denials are nexus/originality/voluntariness failures, not culpability denials. CFTC: 1 culpability mention — on an awarded claimant.
- **Honesty caveat:** factor_culpability_present fires on the 7-factor boilerplate footnote (schema "Factor language paradigm 2"); substantive application is redacted. So the DB shows culpability is **routinely weighed while still awarding** — it cannot quantify "N culpable insiders paid." Frame as "weighed as a discount, not a bar," not as a precise headcount.

## Comparator ladder (lenient → harsh; primary-verified)
1. **FinCEN** (target): conviction-only bar (c)(5)(i)(B); culpability = decrease factor (e)(3)(iii)(D).
2. **SEC 21F**: same — 15 U.S.C. 78u-6(c)(2)(B) bars only on conviction; Rule 21F-6(b)(1) (17 CFR 240.21F-6) lists culpability under "factors that may **decrease** the amount of an award."
3. **FCA** 31 U.S.C. 3730(d)(3): "planned and initiated" → court **MAY reduce** share (discretionary, no bar); "convicted of criminal conduct arising from his or her role" → mandatory dismissal. = reduce-for-culpability, bar-only-on-conviction.
4. **DOJ CWAPP** (harshest pole): categorically excludes anyone who "meaningfully participated" (directing/planning/initiating/knowingly profiting), narrow U.S.S.G. 3B1.2 "least culpable" exception. **NOTE:** this is DOJ's program, **NOT CFTC** — CFTC (17 CFR 165) treats culpability as a decrease factor; do not attribute a "meaningful-participation bar" to CFTC.

## Throughline
NPRM design (conviction-only + culpability-as-(e)(3)(iii)(D)-decrease + (h) no-amnesty) ↔ SEC 21F-6(b)(1)/FCA 3730(d)(3) (reduce-don't-bar) ↔ outcomes (0/1,669 conviction bars used; culpability routinely weighed among the paid). Broadening to civil-liability pushes toward the DOJ-CWAPP pole and deters the highest-value insider tips.

## Fix
Retain conviction-only (c)(5)(i)(B); **decline** RFC #5's civil-liability bar — the (e)(3)(iii)(D) decrease factor is the calibrated middle lever SEC/FCA already use. **Delete** the FinCEN-added foreign-official (c)(5)(ii) and Congress/SRO (c)(5)(i)(A) categorical exclusions, or convert them to discretionary decrease factors, so AML/sanctions insiders are not categorically foreclosed.

## Caveats
DESCRIPTIVE not causal — 0/1,669 shows these programs don't *use* a culpability bar; it doesn't prove broadening would reduce tips (no counterfactual). Foreign-official leg is design/mechanism only (no nationality field in DB). External legal cites verified vs primary sources (Cornell CFR/USC, DOJ CWAPP guidance); pin exact CFR text before final filing.

## Method
DB query-only against frozen `02build/wb.db` (`mode=ro`) via python sqlite3 (no sqlite3 CLI on box): SEC outcome × culpability cross-tabs, full-corpus `denial_reason_text` term sweeps (convict + adversarial superset: guilty/plea/sentenc/criminal/felony/21F-16/78u-6(c)(2)/ineligib/exclud/culpab/wrongdo/perpetrat/orchestrat/egregious/jeopardize), CFTC corroborator. FinCEN anchors from VERIFIED `context/src/nprm_section_index.md` only. Comparator + statutory-scope cites verified against primary sources (Cornell LII / House OLRC for 31 U.S.C. 5323(c)(2), 3730(d)(3); 17 CFR 240.21F-6; DOJ CWAPP guidance). 4 refutable claims run through adversarial review (3 survive, 1 weakened on a citation split — see 01_findings.md).

## STATUS
**FILED + RE-VERIFIED 2026-06-01.** DB reproduced byte-for-byte (10 barred all frivolous_bar; 0 convict mentions across 1,162; culpability 146aw/7den/3NULL; CFTC 0 barred → 0/1,669 conviction-or-culpability bars). Statutory scope PINNED to primary: 31 U.S.C. 5323(c)(2) lists exactly 3 ineligible classes (regulator-members / convicted / improper-submission); Congress, SRO, and foreign officials ABSENT → FinCEN's (c)(5)(i)(A) + (c)(5)(ii) are regulatory additions (supports the narrow-the-added-exclusions ask). Provenance note added to FILING; letter body + PDF unchanged.
>
> SYNTHESIZED + ADVERSARIALLY VERIFIED (2026-05-29). Comment-ready. 3/4 refutable claims survive; claim 4 (SEC comparator cite) WEAKENED → reframed: pair 17 CFR 240.21F-6(b)(1) (decrease factor) with 15 U.S.C. 78u-6(c)(2)(B) (conviction bar) — do NOT cite 21F-6(b)(1) alone for the bar. Two precise corrections baked in: (a) the 10 SEC "barred" are `frivolous_bar` (21F-8(e) abuse-of-process), NOT culpability bars; (b) "meaningful-participation" categorical bar = DOJ CWAPP, NOT CFTC. Follow-on peers flagged: `fincen_foreign_official_exclusion`, `fincen_culpability_award_haircut`.
