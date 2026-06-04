# FinCEN's attorney-client-privilege exclusion (RFC #10) — narrow the foreign-privilege add-on and import SEC's bounded carve-backs

> Comment on **31 CFR 1010.930(c)(5)(iv)(A)(1)** — the attorney-client-privilege / work-product eligibility exclusion (RFC #10, the §IV eligibility request for comment).
> All NPRM claims anchored to `context/src/nprm_section_index.md` + the live Federal Register text of 91 FR 16328.

## Problem
- **NPRM provision:** `31 CFR 1010.930(c)(5)(iv)(A)(1)` (RFC #10, §IV question #10; provision discussion NPRM PDF p.26, RFC at p.48; `nprm_section_index.md` lines 79, 82, 177). A whistleblower is **ineligible** if original information was obtained "through a communication that was subject to attorney-client privilege or work product doctrine, **or a similar legal concept provided for under foreign law**, unless the disclosure is otherwise permitted by the applicable Federal or state law and/or attorney conduct rules."
- **What it proposes / the design choice:** A categorical eligibility BAR for privilege-sourced information, with three companion subparagraphs: (A)(2) legal-representation-for-own-benefit; (A)(3) court-determined criminal means; (A)(4) the anti-evasion "derived from an excluded person" sweep. FinCEN states the exclusion "is not required by the statute," its purpose being "to avoid creating an incentive for attorneys or others to breach attorney-client privilege to seek an award."
- **Why it is contestable:** RFC #10 expressly asks whether the exclusion "strike[s] the appropriate balance between respecting a company's attorney-client privilege and avoiding a chilling effect on whistleblowers." Two seams in the verified text risk over-chilling lawful insiders: (1) an **unguided foreign-privilege add-on** ("or a similar legal concept provided for under foreign law") with no defining standard, broader than SEC; (2) the **(A)(4) derivative exclusion**, which (as indexed) lacks the two express carve-backs SEC bounds the identical mechanism with.

## Why it harms (the mechanism)
- **Who is harmed / which program objective:** Well-placed insiders (especially **non-U.S. natural persons**, whom FinCEN expressly makes eligible at (a)(12)) who learned of a violation through or adjacent to legal channels but hold no waivable privilege themselves. The program objective harmed is **attracting the well-placed insiders the BSA/IEEPA/TWEA/Kingpin program depends on** for tips it cannot otherwise get.
- **How the design produces the harm (causal mechanism, spelled out):**
  1. **Foreign-privilege vagueness:** A non-U.S. insider cannot know which foreign doctrines ("a similar legal concept provided for under foreign law") disqualify them. Faced with undefined ex-ante eligibility risk, the rational insider stays silent → fewer tips from exactly the cross-border population the covered statutes target.
  2. **Derivative sweep without carve-backs:** SEC bounds its identical derivative exclusion (21F-4(b)(4)(vi)) with two express exceptions — information "not excluded from that person's use," and information "about possible violations involving that person." If FinCEN's (A)(4) omits these (an open verbatim-text item), an insider who *independently corroborates* a violation, or who is *reporting on the privilege-bound person himself*, could be swept out — chilling the very disclosures the program wants.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| Confidentiality/privacy is a high-frequency WB litigation front | `context/threads/_augmentation/irs_legal_issue/extractions.jsonl` (N=46 IRS Tax Court WB opinions) | **10/46 (21.7%)** cite 26 U.S.C. 6103; **7/46 (15.2%)** are anonymity/sealing; **23/46** turn on gatekeeping/privacy mechanics (jurisdiction 11 + timeliness 5 + anonymity 7). **ANALOGY ONLY** — 6103 is taxpayer-privacy, NOT attorney-client privilege; corpus has **ZERO** attorney-client-privilege holdings (verified by regex). |
| SEC privilege carve-out (comparator) | 17 CFR 240.21F-4(b)(4)(i)-(vi); SEC release 34-64545 | Verified live vs Cornell LII + govinfo. |
| FinCEN provision text | live Federal Register 91 FR 16328 / FR XML (2026-06271) + `nprm_section_index.md` | Verbatim foreign-law phrase confirmed on primary source; re-anchor cites to live FR, not the non-extractable local web-print PDF. |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **SEC does it this way:** 21F-4(b)(4)(i) privilege exclusion carries an express exception ("unless disclosure … would otherwise be permitted by an attorney pursuant to §205.3(d)(2) … the applicable state attorney conduct rules, **or otherwise**"); 21F-4(b)(4)(vi) bounds the derivative exclusion with two carve-backs; adopting release 34-64545 confirms facts do not become privileged merely because counsel was consulted. SEC's bar is purely **domestic** — no foreign-privilege concept.
- **The outcome that resulted:** A litigated, defined safe harbor that lets lawyer-insiders know ex ante when disclosure is permitted, while still discouraging privilege breach.
- **So FinCEN's choice implies:** By **adding** an undefined foreign-privilege concept and (as indexed) **omitting** SEC's two derivative carve-backs, FinCEN's bar reaches further than SEC's on the dimensions that matter for chilling cross-border insiders — exactly the balance RFC #10 asks about.

## Analysis
- IRS augmentation re-count is reproducible in-line: `python` over `context/threads/_augmentation/irs_legal_issue/extractions.jsonl` → `Counter(legal_issue_category)`, `sum(cites_6103)`, outcome split of the 10 6103-citing opinions, and a privilege-regex absence check. Outputs captured in `data/stats.json`.
- Primary-source anchor verification: live FR XML for the (A)(1) verbatim text; Cornell LII / govinfo for 17 CFR 240.21F-4(b)(4).
- The IRS extractions (N=46) are reused as **corroborating salience** evidence only — explicitly NOT a direct privilege dataset.

## The fix (specific, superior, evidenced)
- **Proposed change to the provision:** (a) **Define or cabin** "similar legal concept provided for under foreign law" so a non-U.S. WB can determine ex ante which foreign doctrines disqualify; (b) **import SEC's two derivative carve-backs verbatim** into (A)(4) — the "not-excluded-from-that-person's-use" limiter and the "reporting violations involving that person" safe harbor; (c) **clarify** that the (A)(4) derivative exclusion does not bar an insider who *independently corroborates* a violation involving a privilege-bound person (SEC 34-64545: facts aren't privileged merely because counsel was consulted).
- **Why it is superior, tied to the harmed group/objective:** Preserves FinCEN's legitimate anti-breach purpose while removing the ex-ante uncertainty that chills the cross-border, well-placed insiders the covered statutes depend on.
- **Evidence it works (which program already does it + its outcome):** SEC's bounded, domestic carve-out (21F-4(b)(4)(i),(vi); 34-64545) has run since 2011 with a defined safe harbor and no foreign-privilege ambiguity.

## Headline numbers
| Metric | Value | Source (verified) |
|---|---|---|
| IRS WB opinions citing 26 U.S.C. 6103 | 10/46 (21.7%) | `extractions.jsonl` |
| IRS WB opinions = anonymity/sealing | 7/46 (15.2%) | `extractions.jsonl` |
| IRS WB opinions turning on gatekeeping/privacy mechanics | 23/46 (jurisdiction 11 + timeliness 5 + anonymity 7) | `extractions.jsonl` |
| Outcomes of the 10 6103-citing opinions | 4 denied / 3 procedural_win / 2 mixed / 1 remanded | wb.db `irs_opinions.outcome` |
| Attorney-client-privilege holdings in IRS corpus | **0** | regex over all text fields |
| FinCEN privilege exclusion statutorily required? | No ("not required by the statute") | NPRM p.26 |

## Summary of findings
The "FinCEN safe-harbor is materially narrower than SEC (drops §205.3(d)(2)/'or otherwise')" claim is **refuted** — FinCEN's "otherwise permitted by the applicable Federal or state law and/or attorney conduct rules" is a broad genus that subsumes SEC's species; do not assert a missing escape valve. The two **comment-worthy** seams are (1) the **foreign-privilege add-on** (holds on two primary-source lines — FR XML + Federal Register text) and (2) the **(A)(4) derivative carve-back omission** (a shared mechanism with a FinCEN-specific narrowing; turns on the verbatim (A)(4) text). IRS 6103 evidence holds as a confidentiality-**salience** analogy, not privilege frequency (corpus has zero privilege holdings). See `01_findings.md`; the filing copy is `02_privilege_comment_FILING.md`.

FinCEN (c)(5)(iv)(A)(4), confirmed via govinfo FR, is a blanket derivative bar ("an individual who acquires information from another individual who is ineligible ... is similarly ineligible"), **with no carve-backs** → the import-SEC fix is load-bearing. SEC 21F-4(b)(4)(vi)'s two carve-backs are verified verbatim (Cornell LII); (b)(4)(i) is purely domestic; the FinCEN (A)(1) foreign-law phrase is confirmed verbatim. IRS counts: 10/46 cite 6103, 7/46 anonymity, 23/46 gatekeeping, 0 privilege holdings (salience only).

## Open question
- A broader docket (SEC OWB award-claim appeals, federal-court WB privilege rulings) would QUANTIFY attorney-client-privilege litigation directly — the IRS N=46 corpus cannot.
