# FinCEN NPRM — Section-Mined Index & Comment-Relevance Map

**Document:** "Whistleblower Incentives and Protections," Notice of Proposed Rulemaking
**Citation:** 91 FR 16328; FR printed pp. **16328–16386** (59 FR pages). FederalRegister.gov web-render = **148 PDF pages** (the local copy).
**Doc number:** 2026-06271 · **RIN:** 1506-AB57 · **Docket:** FINCEN-2026-0067 · **Published:** 04/01/2026 (filed 3-31-26) · **Comment deadline: 2026-06-01**
**Agency:** Financial Crimes Enforcement Network (FinCEN), Treasury · Signed by Director **Andrea M. Gacki**
**Proposed CFR:** revises a **single section, 31 CFR 1010.930** (renames "Rewards for informants" → "Whistleblower Incentives and Protections"). Part 1010 = General Provisions, Chapter X.
**Statutory base:** 31 U.S.C. 5323, as enacted by AML Act of 2020 §6314 (FY21 NDAA) and amended by the AML Whistleblower Improvement Act of 2022 (Consolidated Appropriations Act, 2023).
**Covered statutes (4):** BSA (31 U.S.C. subch. II of ch. 53), **IEEPA** (50 U.S.C. ch. 35), **TWEA** (50 U.S.C. 4305/4312), **Foreign Narcotics Kingpin Designation Act** (21 U.S.C. 1901 et seq.), incl. conspiracies.

**Local files:** `context/src/nprm_91fr16328.pdf` (the NPRM). Read end-to-end via the Read tool (pages 1–148): preamble §§I–III, RFCs §IV, regulatory analysis §VI (incl. PRA), verbatim codified text of §1010.930, footnotes 1–123, and the Form TCR / Form WB-APP appendices.

> Pages below are **PDF pages** (1–148). FR printed-page anchors are given where the text marks them (e.g., "printed page 16329"). Quotations kept to a few words (copyright). Everything else is paraphrase.
> **CORRECTNESS NOTE (read me):** an earlier draft of this file contained fabricated provisions (a "$300M FinCEN Fund cap," "31 CFR 1031.x" cites, a "direct-district-court / no-OSHA" retaliation route, a specific SOL). **All were wrong and have been removed.** The verified facts: the CFR section is **1010.930**; the Financial Integrity Fund has **NO stated balance cap** in this rule (only "subject to amounts available" + deferred payment); anti-retaliation routes through the **Department of Labor** then district court (per §III.F.3 / 5323(g)(2)); the rule states **no SOL**. The $300M cap is an **SEC** feature (15 U.S.C. 78u-6(g)(3); see `context/schema/sec.md`), not FinCEN's.

> **Relevance-tag vocabulary:** award-structure/caps · mandatory-vs-discretionary · award-percentage-range · funding-mechanism · eligibility/who-qualifies · original-information/voluntary · related-action/alternative-remedy · anti-retaliation · confidentiality/anonymity/attorney-submission · claims-process/deadlines/timing · appeals/judicial-review · internal-reporting · definitions

---

## PART 1 — PREAMBLE / DISCUSSION (SUPPLEMENTARY INFORMATION)

### I. Scope — PDF p.3
- **Summary:** Implements 31 U.S.C. 5323. Rule covers definitions, submission procedures, eligibility, award application, adjudication, protections, appeals. FinCEN consulted DOJ per 5323(i).
- **Tags:** (frames everything) · definitions

### II.A — AML Act & AML Whistleblower Improvement Act — PDF p.4–5
- **Summary:** AML Act 2020 amended 5323: awards to one+ WBs who **voluntarily** gave original info to **employer, Treasury, or DOJ** leading to successful enforcement of a covered action; covered action = sanctions **>$1,000,000**; **up to 30%**; awards then were **"subject to amounts made available by appropriation."** Repealed old 5328. The 2022 Improvement Act: (1) expanded scope to **IEEPA/TWEA/Kingpin** + conspiracies; (2) added a **10% minimum** of collected sanctions; (3) created a **revolving fund** ("Financial Integrity Fund") payable **without further appropriation**.
- **Tags:** award-structure/caps, award-percentage-range, funding-mechanism, eligibility/who-qualifies
- **Contestable / note:** The original "subject to appropriation" → later "revolving fund, no appropriation" history is the agency's own evidence that **funding mechanism is outcome-determinative** for timely payment. The 10% floor + 30% ceiling are statutory.

### II.B — Overview of Covered Statutes — PDF p.5–7
- **Summary:** Defines BSA/IEEPA/TWEA/Kingpin enforcement landscape: OFAC (sanctions), OIS (Outbound Investment Security Program, EO 14105), DOJ (Data Security Program, EO 14117). **IRS** holds delegated BSA authority (FBAR etc., 31 CFR 1010.810(c)/(g)) — **IRS actions are excluded from "covered action"** (p.18–19).
- **Tags:** definitions, related-action/alternative-remedy, eligibility/who-qualifies
- **Contestable / note:** IRS/FBAR exclusion creates a **program-boundary gap**: such a tip may still be a *related* action or go to the IRS WB program. Overlap surface for the comment (RFC #11-type coordination, though not enumerated; and §1010.930(e)(3)(v)).

### II.C — Objective — PDF p.7
- **Summary:** Incentivize reporting of BSA/IEEPA/TWEA/Kingpin violations to Treasury/DOJ/employer; expects increased tips → better enforcement + national security.

### III. Section-by-Section Analysis (begins) — PDF p.7
- **Summary:** Replaces existing 31 CFR 1010.930 ("Rewards for informants"). Organized to track WB lifecycle: (a) Definitions; (b) Submission of original information; (c) Eligibility; (d) Award application; (e) Adjudication; (f) Confidentiality & protections; (g) Appeals; (h) No amnesty.

---

## PART 2 — REGULATORY TEXT (31 CFR 1010.930) — discussion + verbatim codified text

> Codified text appears verbatim at PDF p.86–103. Section-by-section discussion is at p.7–46. Page cites below point to the verbatim text where useful.

### §1010.930(a) — Definitions — PDF p.10–11 (disc.) / p.86–89 (text)
- **Summary (key defined terms):**
  - **(a)(1) Appropriate agency or authority** — Federal/state agency with enforcement authority (Treasury, DOJ, state AG re criminal, state regulator).
  - **(a)(2) Collected** — monies deposited & credited; **at FinCEN's discretion + an advance/amortizing-payment agreement**, may count sanctions "reasonably expected to be deposited" (installments).
  - **(a)(3) Covered Action** — single Treasury/DOJ action under a covered statute, **sanctions >$1,000,000**; (i) excludes sanctions the WB paid; (ii) **excludes IRS-brought / IRS-delegated actions**; **(iii) FinCEN MAY treat 2+ actions arising from substantially the same facts, enforced at substantially the same time, as one covered action — including aggregating sub-$1M actions to exceed $1M.**
  - **(a)(4) Covered Statute** — BSA / IEEPA / TWEA / Kingpin (verbatim cites).
  - **(a)(5) Independent Analysis / (a)(6) Independent Knowledge** — analysis can use public info if it yields non-public insight; knowledge need not be first-hand.
  - **(a)(7) Monetary Sanctions** — penalties, fines, settlements, disgorgement, interest; **excludes forfeiture, restitution, victim-compensation** (incl. VSSTF).
  - **(a)(8) Original Information** — 4 elements: independent knowledge/analysis; not known to Treasury/DOJ; not exclusively from a hearing/report/audit/news/**"any other publicly available source"**; provided after 1/1/2021 (BSA) or 12/29/2022 (IEEPA/TWEA/Kingpin).
  - **(a)(9) Related Action** — action by an appropriate agency based on the WB's original info that led to a covered action.
  - **(a)(10) Successful Enforcement** — final (consent order/settlement/plea, or final judgment + appeals exhausted).
  - **(a)(11) Department of the Treasury** — **includes FinCEN AND OFAC.**
  - **(a)(12) Whistleblower** — any individual, or 2+ acting **jointly**; **individuals only** (no entities); U.S. or non-U.S. natural persons.
- **Tags:** definitions, eligibility/who-qualifies, original-information/voluntary, related-action/alternative-remedy, award-structure/caps
- **Contestable / RFC anchors:**
  - **AGGREGATION IS DISCRETIONARY ("FinCEN MAY")** (a)(3)(iii) — contrast **SEC Rule 21F-4(d)(1)** which aggregates by rule. RFC #2 asks whether to require "substantially the same time"/factors. ⚑ A WB with a genuine multi-action tip has no *right* to aggregation.
  - **$1,000,000 threshold** is statutory (a flat $1M, no inflation index in this rule). Combined with "many BSA actions fall below $1M," the *effective* coverage is narrow.
  - **Forfeiture excluded from "monetary sanctions"** (a)(7) → **footnote 84** flags the **DOJ-vs-FinCEN award-base mismatch**: DOJ Corporate WB awards are based **solely on forfeiture**; FinCEN bases awards on **penalties (excludes forfeiture)**. A forfeiture-only resolution yields **no FinCEN award**; a penalty-only one yields no DOJ award. ⚑ Coverage-gap / forum-mismatch.
  - **"any other publicly available source"** (a)(8)(iii) is FinCEN's **addition** beyond the statute (p.10) — narrows originality vs internet-copied info.

### §1010.930(b) — Submission of original information — PDF p.8–14 (disc.) / p.89–90 (text)
- **Summary:** (b)(1)(i) submit via **Form TCR** (or successor / "another manner authorized by FinCEN"); each WB & attorney **certifies** truth; joint filers each file own TCR. (b)(1)(ii) **may submit anonymously through an attorney** — but a WB **may also self-submit, no attorney required** for the *tip* (anonymity-without-counsel is allowed at the tip stage; contrast the *award-application* stage, (d)(3)). (b)(2) if WB gave info to another Treasury component/DOJ/employer, must **also** give it to FinCEN within a **"reasonable time"**; priority date = first submission. 120-day wait (per (c)(5)(iii)) noted.
- **Tags:** confidentiality/anonymity/attorney-submission, original-information/voluntary, claims-process/deadlines/timing
- **RFC:** #3 — should "reasonable time" be a **specific number of days**? (p.47)
- **Contestable / note:** "reasonable time" is undefined (RFC #3). FinCEN promises separate guidance — **a log/TODO, not a resolution** (define it in the rule). Pre-effective-date submissions deemed timely (p.12).

### §1010.930(c) — Whistleblower eligibility — PDF p.13–28 (disc.) / p.90–94 (text)
- **(c)(1) In general** — eligible if: (i) voluntarily provided original info; (ii) was the **original source**; (iii) info **led to successful enforcement** of a covered/related action; (iv) provides further info/testimony on request.
- **(c)(2) Voluntariness** — voluntary if **before** any request/inquiry/demand directed **to the WB / WB's attorney** (or in some cases the WB's *employer*). Covers formal (subpoena) & informal requests.
- **(c)(3) Original source** — derived from WB's independent knowledge/analysis; WB bears burden.
- **(c)(4) Led to successful enforcement** — **(ii)(A)** for **new** conduct: info "sufficiently specific, credible, and timely" to cause an examination/investigation **and** an action was enforced based on it; **(ii)(B)** for conduct **already under investigation**: info **"significantly contributed."** **(iii)** employer-first-then-FinCEN still counts as WB-reported.
- **(c)(5) Ineligibility:** (i)(A) **gov/regulator/SRO/Treasury/DOJ/law-enforcement/Congress** members acting in normal duties (FinCEN **adds Congress + SRO** beyond statute); (i)(B) **convicted of a related crime**; (ii) **foreign officials** (FinCEN adds, not statutorily required, foreign-relations rationale); **(iii) 120-day wait** for **officers/directors/trustees/partners** AND **audit/compliance personnel** before reporting to FinCEN; (iv)(A) info via **attorney-client privilege / work product**, via legal representation used for own benefit, by court-determined criminal means, or **derived from an excluded person**; (iv)(B) **false statements** in the submission.
- **(c)(6) Permanent bar** — FinCEN **may** bar an individual **or their attorney** for: **≥3 frivolous award applications**; **≥3 frivolous submissions**; or misleading an agency/SRO/Congress. 30-day notice to respond. Barred attorney can't represent **anyone** in the program.
- **Tags:** eligibility/who-qualifies, original-information/voluntary, internal-reporting, confidentiality/anonymity/attorney-submission
- **RFC anchors:** #4 (are ineligibility criteria right? should the (c)(5)(iii) categories ever be eligible w/o the 120-day wait?); #5 (is the **conviction-only** culpable-WB bar **too narrow**? should civil-liable WBs be barred?); #10 (does the attorney-client-privilege exclusion (c)(5)(iv)(A)(1) balance privilege vs chilling WBs?).
- **Contestable / note:** ⚑ **Conviction-only bar** (c)(5)(i)(B): culpable-but-unconvicted insiders **stay eligible** (consistent with "no amnesty," h). **120-day wait** = SEC-21F-4(b)(4)(v)-style internal-reporting accommodation, but here a hard **eligibility gate** for O/D/trustee/partner + audit/compliance. Internal reporting is **not required**; appears as a discretionary **plus-factor** only at (e)(3)(iii)(F). The **foreign-official** and **Congress/SRO** exclusions are FinCEN-added (beyond statute).

### §1010.930(d) — Submission of an award application — PDF p.28–31 (disc.) / p.94–96 (text)
- **(d)(1) Timing** — apply on **Form WB-APP within 90 days** of a **Notice of Covered Action (NoCA)** (covered action); within **180 days** of the later of NoCA publication or successful enforcement (related action). **WBs bear COMPLETE responsibility to monitor for NoCAs**; Treasury/DOJ **need not notify** them.
- **(d)(2) Form** — Form WB-APP via online portal; certified.
- **(d)(3) Anonymous award application** — to apply anonymously, **MUST be represented by an attorney** (attorney signs/submits; retains WB-signed original; discloses identity to FinCEN on request before payment). (Anonymity at the *tip* stage does not require counsel; anonymity at the *award* stage does.)
- **(d)(4) Withdrawal** — may withdraw a WB-APP anytime.
- **Tags:** claims-process/deadlines/timing, confidentiality/anonymity/attorney-submission, appeals/judicial-review
- **RFC anchors:** #6 (is **90 days** enough?); #7 (should WBs bear the burden of tracking related actions; is **180 days** enough?).
- **Contestable / note:** ⚑ **No good-cause/excusable-neglect exception** in the 90/180-day text — a strict bar (SEC Rule 21F-10(b) is also 90 days but has an "extraordinary circumstances"/equitable thread per `sec.md`). ⚑ **"Complete responsibility to monitor"** + the **~3% tip→application conversion** (footnote at p.58) suggests many eligible WBs never apply — an access/notice problem. **Attorney-gated award anonymity** = access barrier for unrepresented/low-income WBs.

### §1010.930(e) — Award adjudication — PDF p.31–46 (disc.) / p.96–100 (text)
- **(e)(1) Eligible whistleblower** — FinCEN determines eligibility per (c).
- **(e)(2) Agreements** — before payment, WB must sign a **confidentiality agreement** and, in appropriate cases, an **advance or amortizing payment agreement** (the installment/Fund-shortfall mechanism).
- **(e)(3) Amount of award:**
  - **(i) In general — "FinCEN WILL make an award … in an aggregate amount of not less than ten (10) percent and not more than thirty (30) percent"** of collected sanctions. Excludes amounts paid by the WB or by an entity whose liability is based on conduct the WB directed/controlled.
  - **(ii) Multiple WBs** — separate awards each; **aggregate 10–30% cap** across all.
  - **(iii) Factors ("FinCEN SHALL consider"):** (A) significance; (B) assistance (incl. by counsel); (C) programmatic deterrence interest; (D) **culpability**; (E) **unreasonable delay**; (F) **internal-compliance use/undermining**; (G) other-agency/SRO conclusions.
  - **(iv) Certain awards of $15M or less — presumption of MAXIMUM 30%** when 30% of collected sanctions is **≤$15,000,000**, unless paying max would undermine integrity/objectives; if applied, factors (D)–(G) need not be weighed.
  - **(v) Actions subject to multiple awards programs** — if another federal/state WB program paid/will pay for the **same related action**, FinCEN **may** consult and **may award <10%** so long as combined ≥10%. (anti-double-recovery; overlap coordination)
  - **(vi) Related action awards** — only if FinCEN has sufficient info to confirm the related-action elements (note: 26 U.S.C. 6103 may bar IRS info-sharing → footnote 84-area discussion p.36).
- **(e)(4) Disposition** — **Preliminary determination** (writing) → WB has **≥30 days** to respond → **Final determination**. (iii) FinCEN **periodically publishes** final award determinations/press releases consistent with confidentiality.
- **(e)(5) Availability of funds** — payment **"subject to amounts available in FinCEN's 'Financial Integrity Fund'" (5323(b))**; **if insufficient, paid "when amounts become available"**; FinCEN **prioritizes** outstanding payments **at its discretion**. (= deferred payment) **NO balance cap stated.**
- **(e)(6) Entitlement to payment** — only to the extent sanctions are actually **collected**.
- **(e)(7) Timing of payment** — later of (i) collection date or (ii) completion of the **appeals process** for all claims from that NoCA/related action.
- **Tags:** mandatory-vs-discretionary, award-percentage-range, award-structure/caps, funding-mechanism, related-action/alternative-remedy, claims-process/deadlines/timing
- **RFC anchors:** #8 (are the (e)(3)(iii) factors right?); **#9 — is the $15M ceiling for the max-award presumption right (too high/low)?** (p.48).
- **Contestable / note (MAJOR):**
  - ⚑ **MANDATORY-vs-DISCRETIONARY, precisely:** **(e)(3)(i) "FinCEN WILL make an award … 10–30%"** is mandatory **once a WB is eligible**, but **(g)(1)** makes "**whether, to whom, or in what amount**" **discretionary**, and the upstream gates (eligibility under (c), the (c)(4) "led to enforcement" finding, **whether to post a NoCA at all** per (d)(1)) are all FinCEN-discretionary. Net: structurally **similar to SEC/CFTC** ("shall pay if eligible; eligibility & amount discretionary"), **NOT** a naked "may decline to pay." *Do not overstate this as "discretionary award."* The contestable surface is the **discretion over the gates** (esp. non-posting of NoCA — see appeals).
  - ⚑ **$15M max-award presumption** (e)(3)(iv) is the **direct analog to SEC Rule 21F-6(c)** — but SEC's threshold is **$5M** (reaches ~75% of awardees per `sec.md`). FinCEN's is **$15M = 3× SEC**. This is a **WB-favorable** design and a clean throughline (RFC #9 invites comment on the exact number). Genuinely notable; worth analyzing whether $15M is well-calibrated to BSA action sizes.
  - ⚑ **Funding/deferred payment** (e)(5) + (e)(2) amortizing agreements: a single mega-action can outstrip the Fund → WB **paid "when available."** The cautionary comparator is **CFTC's $100M deposit-TRIGGER** (funding volatility, emergency extensions; **S.2500 proposed raising the trigger to $300M but was NOT enacted — the $100M deposit trigger under 7 U.S.C. 26(g)(3)(A) remains operative; CFTC CPF audited 9/30/2025 net position ~−$142M** — see `context/schema/cftc.md`), vs **SEC's $300M self-replenishing cap** (15 U.S.C. 78u-6(g)(3)). FinCEN's Fund has **no cap and no trigger stated** — so the design question is **prioritization rules + deposit adequacy**, not a cap. (Note: this NPRM does **not** enumerate a Fund-cap RFC; raise it under §IV #17-style "all aspects" + §VI.F.)
  - **Award AMOUNT not appealable** (see (g)).

### §1010.930(f) — Confidentiality and protections — PDF p.40–44 (disc.) / p.100–102 (text)
- **(f)(1) Sharing original info** — shared with Treasury & DOJ; **discretionary** sharing with other/**foreign** authorities.
- **(f)(2) Confidentiality** — FinCEN **shall not disclose** identity-revealing info, **except**: (A) to a defendant/respondent in a **public proceeding** (incl. Sixth Amendment/Brady/Giglio in DOJ criminal cases); (B) to any appropriate/foreign authority to accomplish covered-statute purposes; (C) Privacy Act; (D) with **WB consent**. **(ii) Rule of construction** — doesn't limit DOJ presenting info to a **grand jury** or sharing with witnesses/defendants in ongoing investigations.
- **(f)(3) Prohibition against retaliation** — no employer may discharge/demote/suspend/threaten/**blacklist**/harass for lawful acts under **5323(g)(1)(A)–(C)**; "whistleblower" defined broadly for this purpose. Per §III discussion (p.43): a retaliated WB may **file a complaint with the Department of Labor** (29 CFR 1992.101–.115) and **in certain circumstances** bring a **district-court** action under **5323(g)(2)**; FinCEN may also enforce via 5323(g)(1)/5321. Protection applies **regardless of award eligibility**.
- **(f)(4) Anti-impeding** — no person may impede direct communication with Treasury/DOJ about possible violations.
- **(f)(5) Non-waiver** — rights can't be waived by any agreement; **no predispute-arbitration** agreement is valid/enforceable for 5323 disputes (statutory, 5323(j)(1)).
- **Tags:** confidentiality/anonymity/attorney-submission, anti-retaliation
- **RFC anchors:** none enumerated specifically here (confidentiality/foreign-retaliation is **not** a separately numbered RFC in §IV — earlier draft's "RFC #16" was fabricated).
- **Contestable / note:**
  - **(f)(4) anti-impeding** + **(f)(5) anti-arbitration / non-waiver** mirror **SEC Rule 21F-17** and Dodd-Frank — **strong, praiseworthy** provisions worth endorsing/preserving.
  - ⚑ **Anti-retaliation routes through DOL** (SOX-style administrative path), THEN district court "in certain circumstances" — **NOT** a direct district-court action. (Correcting the earlier fabrication.) The rule text itself states **no statute of limitations** and **no damages multiplier** — those derive from statute 5323(g)(2)/DOL, NOT this rule. **Do not assert specific SOL/2x-backpay numbers from this NPRM.**
  - **(f)(2)(A) public-proceeding disclosure** is the WB-safety pressure point; **(f)(2)(B)/(f)(1)** allow **foreign-authority** sharing (foreign-retaliation exposure).

### §1010.930(g) — Appeals — PDF p.44–46 (disc.) / p.102–103 (text)
- **Summary:** (g)(1) any determination (whether/to-whom/amount) is **FinCEN's discretion**; a **final determination may be appealed to a U.S. Court of Appeals within 30 days — EXCEPT the AMOUNT of an award** (amount is **not appealable**). (g)(2) **administrative record** = NoCA, the appellant's tips/applications, the preliminary determination, the appellant's response, + materials FinCEN considered. (g)(3) **excluded** from record: pre-decisional/deliberative, classified, law-enforcement-sensitive, **BSA-reported**, privileged; materials of **other claimants**; documents held **only by other agencies** (e.g., OFAC info not shared with FinCEN).
- **Tags:** appeals/judicial-review
- **Contestable / note (MAJOR):**
  - ⚑ **Award AMOUNT is unappealable** — only whether/to-whom is reviewable. **CORRECTION (verified vs primary statute this run):** this **tracks the SEC model**, not narrower than it — **15 U.S.C. 78u-6(f)** uses the *identical* Dodd-Frank carve-out ("…except the determination of the amount of an award if the award was made in accordance with subsection (b)…"), so SEC's amount is **also unappealable when in-range**; the earlier "SEC amount is reviewable for abuse of discretion" was a propagated error from `schema/sec.md`. FinCEN is narrower than **CFTC only** — **7 U.S.C. 26(f) / 17 CFR 165.13(a)** make "in what amount" expressly appealable (deferential APA §706 review). Strong comment target = urge FinCEN to follow **CFTC** (reviewable amount), not SEC (predictability + meaningful review of the (e)(3)(iii) factors).
  - ⚑ **Appeal presupposes a Final Determination, which presupposes a posted NoCA.** A WB whose tip **never produced a NoCA** (FinCEN declined to post) has **little/nothing to appeal** — an **unreviewable upstream-discretion gap**. (No enumerated RFC invites a no-NoCA contest mechanism — the earlier draft's "RFC #14" was fabricated; raise it under §IV #11 "is the organization clear enough" + the catch-all.)
  - ⚑ **Record excludes other-agency-held + BSA-reported materials** — limits meaningful judicial review of "led to enforcement" findings that often turn on OFAC/DOJ-held facts.

### §1010.930(h) — No amnesty — PDF p.46 (disc.) / p.103 (text)
- **Summary:** Program grants **no amnesty/immunity**; a culpable WB may still report and **remain eligible** unless **convicted** of a related crime ((c)(5)(i)(B)).
- **Tags:** eligibility/who-qualifies
- **Contestable / note:** Reinforces conviction-only bar (RFC #5 asks if too narrow). Consistent with incentivizing well-placed insiders.

### V. E.O. 14294 statement — PDF p.49–50
- **Summary:** Willful violations may carry criminal penalties (31 U.S.C. 5322; mens rea = willfulness). Required criminal-regulatory-offense statement.

### VI. Regulatory Analysis — PDF p.50–83
- **Summary & key numbers (quantitative backbone for the comment):**
  - **Not a "significant regulatory action"**; costs **< $100M/yr**; **RFA certified** no significant small-entity impact (despite acknowledging many small businesses are potential TCR subjects — Tables 5–6); **UMRA** < **$193M** (inflation-adjusted $192.7M, footnote 104).
  - **Baseline tips: ~87 original/yr (2021–2024)**; year-1→2 grew **>6×**, year-2→3 **~2×**; FinCEN expects **doubling or more** post-rule (p.52). **~61% of tips supplemented (avg twice); only ~3% of original tips later filed an award application** (p.58).
  - **~20% of FinCEN tips (2021–Feb 2025) were ALSO filed with SEC/CFTC** (p.62) — overlap/forum-shopping evidence.
  - **Overlapping programs:** **DOJ Criminal Division Corporate Whistleblower Awards Pilot Program** (issued 8/1/2024, revised 5/12/2025) — covers AML/sanctions/cartels (p.61–62, fn 82–84); DOJ NSD VSD; OFAC VSD; SEC §21F; CFTC §23; IRS WB Office.
  - **~2,000,000 potentially affected entities** (Tables 1–2), actual affected population "very small."
  - **Government cost:** **~$1.8M yr1, ~$1.6M/yr after** (GS-15 labor + contracts, fn 88); CBO ~$1M/yr + ~$300k/yr dev (p.65); FinCEN FY2023 appropriated budget **$190.2M** (p.65).
  - **Financial Integrity Fund** = revolving, no appropriation/FY limit; **no balance cap mentioned** (p.66; fn 69 cites 5323(b)(2)-(3)). VSSTF/Crime-Victims-Fund amounts are NOT deposited (fn 92).
  - **PRA:** Form TCR ~**400 responses/yr** (250 original + 150 supplemental projected within 3 yrs); Form WB-APP ~**15/yr** (3% turnover × ~500 rolling TCRs); **total burden 239.47 hrs; total cost $124,461**; OMB Control 1506-XXXX. Of 95 possible TCR questions, **only 23–44 required** (fn 114). Counsel:no-counsel ≈ **2:1** (from SEC/CFTC award data; Platt, *The Whistleblower Industrial Complex*, Yale J. Reg. 40:688 (2023), fn 73/120).
  - **Growth realism (fn 116):** SEC & CFTC didn't double first-year intake until **~year 4**, didn't triple until **~year 8** → FinCEN's "double in 3 yrs" is **arguably optimistic**.
- **Tags:** funding-mechanism, claims-process, award-structure
- **Contestable / note:** The RFA "no significant small-entity impact" certification sits next to FinCEN's own Tables 5–6 showing **most TCR-subject industries are majority small businesses** — a tension a small-entity commenter can probe. The ~3% conversion + "monitor NoCAs yourself" + 87→? tip base are the **data spine** for an access-to-award argument.

---

## PART 3 — EXPLICIT "FINCEN REQUESTS COMMENT ON…" PROMPTS

> **Highest-value comment targets.** There are **TWO numbered RFC sets**: §IV (12 questions, the proposed rule) and §VI.F (7 questions, the regulatory analysis). (The earlier draft's "17 RFCs / #14 / #16" list was fabricated — this is the verified set.)

### §IV — Request for Comment (12 questions) — PDF p.46–48
| # | Topic (paraphrased) | CFR hook | PDF p. | Tag |
|---|---|---|---|---|
| 1 | Are the **definitions** in (a) sufficiently clear; additional terms? | (a) | 47 | definitions |
| 2 | Should "same time"/factors govern treating actions as **one covered action** (aggregation)? | (a)(3)(iii) | 47 | award-structure/eligibility |
| 3 | Should "**reasonable time**" in (b)(2) be a **specific number of days**? | (b)(2) | 47 | claims/deadlines |
| 4 | Are the **ineligibility criteria** right; should (c)(5)(iii) categories be eligible w/o the 120-day wait when needed to prevent injury/impeding? | (c)(5) | 47 | eligibility/internal-reporting |
| 5 | Is the **conviction-only** culpable-WB bar **too narrow** (should civil-liable WBs be barred)? Are the existing culpability offsets enough? | (c)(5)(i)(B) | 48 | eligibility |
| 6 | Is **90 days** enough to apply (covered action)? | (d)(1) | 48 | claims/deadlines |
| 7 | Should WBs **bear the burden of tracking related actions**; is **180 days** enough? | (d)(1) | 48 | claims/deadlines |
| 8 | Are the **(e)(3)(iii) award-amount factors** right; additional factors? | (e)(3)(iii) | 48 | award-percentage-range |
| 9 | Does the **$15M max-award presumption** help incentivize; **is the $15M ceiling right (too high/low)?** | (e)(3)(iv) | 48 | award-structure/percentage |
| 10 | Does the **attorney-client-privilege exclusion** balance privilege vs chilling WBs? | (c)(5)(iv)(A)(1) | 48 | eligibility |
| 11 | Is the **organization** of the regulations clear enough for WBs **without expert advice**? | (whole rule) | 48 | claims-process |
| 12 | Is **separating eligibility (c) from adjudication (e)** helpful or confusing? | (c) vs (e) | 48 | claims-process |

### §VI.F — Additional Requests for Comment (regulatory analysis, 7 questions) — PDF p.83–84
| # | Topic (paraphrased) | PDF p. | Tag |
|---|---|---|---|
| F-1 | Other **affected groups** the assessment missed? | 83 | economic |
| F-2 | Would omitting those parties change the **benefit-cost** conclusion? | 83 | economic |
| F-3 | Other **data sources** for the rule's **economic significance**? | 84 | economic |
| F-4 | Other data on **affected-party expenditures**? | 84 | economic |
| F-5 | Facts/data that change the **RFA small-entity** certification? | 84 | economic/RFA |
| F-6 | Better data on the **attorney-assistance distribution**? | 84 | economic/PRA |
| F-7 | Better data on the **anonymous-filing distribution**? | 84 | economic/PRA |
- **Plus PRA general RFC** (p.83): accuracy of burden estimate; quality/utility; minimize burden; capital/start-up costs.

---

## PART 4 — TOP COMMENT-RELEVANT DESIGN CHOICES (with throughline)

> Format: provision (CFR · FR/PDF p.) → what FinCEN proposes → why contestable → existing-program comparator → throughline.

1. **Mandatory award, discretionary gates** — §1010.930(e)(3)(i) + (g)(1) (PDF p.96/102). "FinCEN **will** make a 10–30% award" once eligible, but **whether/to-whom/amount** and **whether to post a NoCA** are discretionary. *Contestable:* the discretion lives in the **gates** (esp. non-posting of a NoCA, which forecloses appeal). *Comparator:* SEC/CFTC also "shall pay if eligible" with discretionary eligibility/amount (Dodd-Frank §§922/748). *Throughline:* discretionary gates + unappealable amount → predictability ↓ → tip-incentive credibility ↓.

2. **Award AMOUNT is unappealable** — §1010.930(g)(1) (PDF p.102). Only whether/to-whom reviewable (Court of Appeals, 30 days). *Contestable:* an unreviewable amount weakens the 10–30% promise. **CORRECTION (verified vs primary statute):** this **tracks SEC** (15 U.S.C. 78u-6(f) has the *same* "except the determination of the amount of an award if … in accordance with subsection (b)" carve-out — SEC's amount is **also** unappealable in-range; the prior "SEC reviewable for abuse of discretion" was a propagated error from `schema/sec.md`). FinCEN is narrower than **CFTC only**: *Comparator:* **7 U.S.C. 26(f) / 17 CFR 165.13(a)** — CFTC review reaches "in what amount" (deferential APA §706). *Throughline:* unreviewable amount + factor discretion → arbitrary-percentage risk; the fix is to follow CFTC, not SEC.

3. **No mechanism to contest a non-posted NoCA** — §1010.930(d)(1) + (g) (PDF p.94/102). WBs **bear complete responsibility** to monitor; appeal requires a Final Determination, which requires a NoCA. *Contestable:* a meritorious tip that FinCEN declines to convert into a NoCA is effectively unreviewable; pairs with the **~3% tip→application conversion** (p.58). *Comparator:* SEC posts NoCAs and provides denial orders that are appealable. *Throughline:* upstream discretion + monitoring burden → eligible WBs never get paid → program under-delivers.

4. **$1M threshold + discretionary aggregation** — §1010.930(a)(3) (PDF p.86). Flat $1,000,000 (statutory); aggregation of sub-$1M actions is **"FinCEN may,"** not by rule. *Contestable:* SEC **aggregates by rule** (21F-4(d)(1)); FinCEN's own analysis concedes many BSA actions fall <$1M. *Comparator:* SEC Rule 21F-4(d)(1). *Throughline:* narrow coverage + discretionary aggregation → most BSA enforcement uncovered → fewer incentives where AML harm is real. (RFC #2.)

5. **$15M max-award presumption** — §1010.930(e)(3)(iv) (PDF p.98). Presumes 30% when 30%-of-collected ≤ $15M. *Contestable (and praiseworthy):* this is **WB-favorable** and 3× SEC's threshold; RFC #9 asks if $15M is right. *Comparator:* **SEC Rule 21F-6(c) uses $5M** (reaches ~75% of awardees, `sec.md`). *Throughline:* a higher presumptive-max threshold → more full-30% awards on mid-size actions → stronger incentive; analyze calibration to BSA action-size distribution. (RFC #9.)

6. **Funding: deferred payment, no cap, discretionary prioritization** — §1010.930(e)(5)+(e)(2) (PDF p.99/96). Pay "subject to amounts available"; if short, "when available," priority at FinCEN's discretion. *Contestable:* no **prioritization rule** in text; a mega-action could strand WBs for years. *Comparator:* **CFTC $100M deposit-TRIGGER** caused funding volatility/emergency extensions (**S.2500 proposed $300M but was NOT enacted; the $100M trigger under 7 U.S.C. 26(g)(3)(A) remains operative; CPF audited 9/30/2025 net position ~−$142M**, `cftc.md`); **SEC $300M self-replenishing cap** (15 U.S.C. 78u-6(g)(3)). FinCEN has neither cap nor trigger stated. *Throughline:* fund design ↔ payment timeliness ↔ whether WBs trust the bounty. (Raise under §IV #11 + §VI.F.)

7. **Forfeiture excluded from award base (DOJ mismatch)** — §1010.930(a)(7) + fn 84 (PDF p.87/143). FinCEN awards on **penalties**, excludes **forfeiture**; DOJ Corporate WB program awards **only on forfeiture**. *Contestable:* a forfeiture-only resolution = **no FinCEN award**; a penalty-only one = no DOJ award — WBs can fall between programs. *Comparator:* DOJ Corporate WB Pilot (8/2024, rev. 5/2025). *Throughline:* award-base definitions ↔ which outcomes pay ↔ coverage gaps/forum-shopping. (Relates to §1010.930(e)(3)(v) coordination.)

8. **Conviction-only culpable-WB bar** — §1010.930(c)(5)(i)(B) + (h) (PDF p.92/103). Ineligible only if **convicted** of a related crime. *Contestable:* RFC #5 asks if too narrow; conversely, broadening would deter the best-placed insiders. *Comparator:* SEC treats culpability as a **discretionary decrease factor** (21F-6(b)(1)), not a categorical bar (except conviction-adjacent). *Throughline:* culpability treatment ↔ insider participation ↔ how much high-value (often insider) info the program attracts. (RFC #5.)

9. **120-day eligibility wait for insiders/compliance** — §1010.930(c)(5)(iii) (PDF p.92). O/D/trustee/partner + audit/compliance personnel must wait 120 days post-acquisition before reporting to FinCEN. *Contestable:* hard **eligibility gate**, not just a factor; RFC #4 asks if exceptions (injury/impeding) should restore eligibility. *Comparator:* SEC Rule 21F-4(b)(4)(v)/(vi) uses a 120-day construct but as part of the "original information" path, not a flat bar. *Throughline:* internal-reporting accommodation ↔ delay/evidence-loss risk ↔ tip timeliness. (RFC #4.)

10. **Attorney-gated award anonymity** — §1010.930(d)(3) (PDF p.95). Anonymous **award application** requires counsel (the *tip* does not). *Contestable:* access barrier for unrepresented/low-income WBs; FinCEN's own analysis assumes ~50% file anonymously and counsel ≈2:1. *Comparator:* SEC Rule 21F-7(b)/CFTC require counsel for anonymous **claims** too; **IRS** has no equivalent counsel-gated award anonymity. *Throughline:* anonymity mechanics ↔ who can safely come forward ↔ equity of access. (Relates to RFC #11 plain-language usability.)

11. **Undefined "reasonable time" to re-file with FinCEN** — §1010.930(b)(2) (PDF p.89). If a WB reported elsewhere first, must give FinCEN the info within a "reasonable time." *Contestable:* a bright-line-vs-standard question FinCEN itself flags; deferring to "separate guidance" launders the ambiguity. *Comparator:* SEC/CFTC use defined windows for analogous timing. *Throughline:* clarity of deadlines ↔ pro se WB compliance ↔ avoidable eligibility losses. (RFC #3 — define it in the rule.)

12. **Strengths to PRESERVE/PRAISE** — §1010.930(f)(4) anti-impeding + (f)(5) non-waiver/anti-arbitration (PDF p.101) mirror **SEC Rule 21F-17** and Dodd-Frank; the **$15M presumption** (#5); broad anti-retaliation coverage **regardless of award eligibility** (f)(3). A high-taste comment endorses these while fixing the gaps above.

---

## APPENDIX — Provenance, corrections, open items
- **Method:** Full Read-tool pass over all 148 PDF pages (the pypdf text layer was near-empty for body pages; the Read tool's rendering is the source of truth). Cross-checked SEC/CFTC against `context/schema/sec.md` and `context/schema/cftc.md`. Forms TCR/WB-APP themselves are at PDF p.104–139 (field layouts; design substance already captured via §III.B + footnotes 111–114).
- **Corrections to a prior fabricated draft (do not repeat):** CFR is **1010.930** (not 1031.x); **no FinCEN Fund cap** ($300M cap is **SEC's**, 15 U.S.C. 78u-6(g)(3)); aggregation **is** provided (discretionary), not absent; anti-retaliation routes through **DOL**, not direct district court; the rule states **no SOL / no 2× back-pay** (those are statutory/DOL, not in this NPRM); RFCs are **12 (§IV) + 7 (§VI.F)**, not 17. **CFTC deposit trigger is $100M (7 U.S.C. 26(g)(3)(A)), NOT "$300M in 2025"** — S.2500 proposed $300M but was never enacted (died in committee, 118th Cong.); the $100M trigger remains operative and the CPF's audited 9/30/2025 net position is ~−$142M (verified vs `context/schema/cftc.md`; corrects the prior "raised to $300M in 2025" fabrication at the funding-comparator lines).
- **Open verifications for the team (not settled here):** (a) exact statutory text of 31 U.S.C. 5323(f)/(g) to pin the precise "shall/may" boundary and the DOL anti-retaliation remedy (back-pay multiplier, SOL) — pull the U.S. Code; (b) the numeric **Tables 1–24** (rendered as PNGs in the FR web version, not in the text layer) — if exact cell values are needed (e.g., burden hours per scenario, small-entity proportions), pull the govinfo.gov official PDF or the EP01AP26.0xx images; (c) confirm whether any covered-statute threshold is inflation-indexed (this NPRM uses a flat $1,000,000).
