# Thread: FinCEN's appeal record (31 CFR 1010.930(g)(2)–(g)(3)) categorically excludes the other-agency-held facts on which the "led to enforcement" finding turns — making judicial review hollow

> Comment thread for FinCEN NPRM "Whistleblower Incentives and Protections" (91 FR 16328; deadline 2026-06-01).
> Anchored to `context/src/nprm_section_index.md` §1010.930(g) (PDF p.44–46 disc. / p.102–103 text).
> **Distinct** from the sibling unappealable-AMOUNT thread (`fincen_unappealable_amount`): this is the record-SCOPE / record-adequacy defect, not (g)(1)'s amount carve-out.

## Problem
- **NPRM provision:** `31 CFR 1010.930(g)(2)–(g)(3)` (FR 91 FR 16328, PDF p.102–103 text; §III.G disc. p.44–45). Routing per `(g)(1)`: final determination → U.S. Court of Appeals within 30 days (amount excluded from review).
- **What it proposes / the design choice:** (g)(2) defines the appellate "administrative record" as a closed list — FinCEN's final determination, the public Notice of Covered Action (NoCA), the appellant's own tip submissions/applications, the preliminary determination, the appellant's response, and "other materials FinCEN considered." (g)(3) then **excludes** from that record: pre-decisional/deliberative, classified, law-enforcement-sensitive, **BSA-reported**, and otherwise-privileged materials; the materials of **other claimants** on the same NoCA; and — the load-bearing clause — *"Documents and records held with or solely in the possession of other government agencies are not part of the administrative record."*
- **Why it is contestable:** The eligibility finding a denied whistleblower most needs to contest — whether her information "led to the successful enforcement" / "significantly contributed" under §1010.930(c)(4)(ii)(A)–(B) — for a structurally significant class of covered actions (every sanctions action; every blended AML/sanctions resolution) rests on facts held by OFAC or DOJ. "Covered action" reaches Treasury and DOJ actions, and "Treasury" is defined to include FinCEN *and* OFAC (§1010.930(a)(3), (a)(11)). FinCEN has no authority to enforce U.S. sanctions; three of the four covered statutes (IEEPA / TWEA / Kingpin) are enforced by OFAC/DOJ. The (g)(3) text pre-excludes precisely those other-agency-held facts **by category**, before any case-specific weighing. The verified index tags §1010.930(g) **MAJOR** on exactly this point. (No enumerated RFC invites a record-adequacy contest — raise under §IV #11 "is the organization clear enough" + the catch-all.)

## Why it harms (the mechanism)
- **Who is harmed / which program objective:** Denied AML/sanctions whistleblowers seeking review of the dispositive (c)(4) "led to enforcement" finding; and the program's incentive objective (surfacing cross-agency AML/sanctions wrongdoing).
- **How the design produces the harm:** For the sanctions/blended-action class, the dispositive contribution facts sit in OFAC/DOJ files. (g)(3) bars them from the reviewing court by category. FinCEN's curated record then receives the usual presumption of regularity, and the central liability finding becomes **effectively unreviewable**. A right to appeal (g)(1) that cannot reach the determinative facts is a right in name only — dampening the incentive to report in exactly the cross-agency cases the program exists to surface. **Honest scope:** this is a STRUCTURAL category (sanctions + blended actions), not an observed frequency — the program has made zero awards/appeals, so the claim is the named structural class rather than an observed "often turns on." Pure FinCEN-held BSA actions (TD Bank $1.3B, Capital One $390M) are the counter-case where the dispositive material is in FinCEN's own file and (g)(3) does not bite.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| NPRM (g)(1)–(g)(3) verbatim + §III.G OFAC discussion | `context/src/nprm_section_index.md` §1010.930(g); NPRM PDF p.44–45, p.102–103 | VERIFIED anchor |
| IRS 7623(b) record-scope / standard-of-review case law | `context/threads/_augmentation/irs_legal_issue/extractions.jsonl` | 5 `scope_standard_of_review` + 3 `abuse_of_discretion_merits` of 46 opinions; DESCRIPTIVE, small-N |
| Full opinion text (verbatim holdings) | `_augmentation/irs_legal_issue/` (10683-13W, 11099-13W, 769-16W) | T.C. reporter pages; Kasper/Van Bemmelen/972-17W verified vs Tax Notes/Leagle/Freeman Law |
| SEC appealable denial orders | `context/schema/sec.md` + nprm index | index-sourced |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **IRS 7623(b) does it this way:** Tax Court reviews on the administrative record under abuse-of-discretion, BUT a decade of case law REJECTS unilateral agency control of that record — the agency "cannot unilaterally decide what constitutes an administrative record" (Kasper, 150 T.C. No. 2; 10683-13W, 145 T.C. No. 8), §6103(h)(4)(A) AUTHORIZES in-camera submission of the unredacted record and may NOT be used to withhold the record from the court (972-17W, 159 T.C. No. 1), and the court retains discretion to REMAND for completion (769-16W, 159 T.C. No. 2).
- **The outcome that resulted:** Review bites only where the record is complete enough to test the rationale (Rogers, 157 T.C. No. 3 — incoherent record = abuse of discretion, reversed); where the agency controls scope and gets a presumption of correctness (Van Bemmelen 155 T.C. No. 4; Berenblatt 160 T.C. No. 14), denials are nearly impossible to overturn — but the door is never fully shut.
- **So FinCEN's choice implies:** (g)(3) goes FURTHER than even the deferential IRS posture — it doesn't merely presume the record correct; it categorically excludes the OFAC/DOJ-held and BSA-reported materials on which the (c)(4) finding rests, with no compel, no in-camera, and no remand lever. It hard-codes the agency-favorable side of a fight a sibling program spent a decade refusing to resolve by fiat.

## Analysis plan (what scripts in src/ will do)
- No new SQL: this is a design/qualitative thread; the "DB" is the IRS augmentation JSONL, not wb.db. wb.db opened read-only / not modified.
- Evidence = (1) verbatim NPRM (g)(2)–(g)(3) + §III.G OFAC discussion from the verified index; (2) verbatim holding lines from the 8 on-point IRS opinions (codes `scope_standard_of_review` n=5, `abuse_of_discretion_merits` n=3) in `_augmentation/irs_legal_issue/extractions.jsonl`. Counts/quotes recorded in `data/stats.json`.

## Planned LLM augmentations (in this thread's data/, not main DB)
- None new. Reuses the existing `irs_legal_issue/extractions.jsonl` augmentation (the two previously-UNUSED codes).

## The fix (specific, superior, evidenced)
- **Proposed change:** Amend (g)(2)–(g)(3) to adopt the IRS-litigated baseline: (a) bar FinCEN from deeming the record complete where the (c)(4) finding rests on other-agency facts — require those materials INCLUDED under a §6103/sealed protective order (cf. 10683-13W, 972-17W), or, if truly withheld, subject the finding to de-novo/remand review rather than record-deference; (b) add an express remand-for-completion mechanism (cf. 769-16W); (c) place the burden of proving record completeness on FinCEN once a whistleblower makes a substantial showing of omission (inverting the Van Bemmelen/Berenblatt presumption the text would otherwise inherit).
- **Why superior:** restores meaningful review of the dispositive eligibility finding for the harmed group, without sacrificing confidentiality (every IRS WB win above came under a §6103 protective order).
- **Category-split caveat:** the §6103-protective-order fix transfers cleanly to LE-sensitive (qualified privilege) and to OFAC/other-agency-held material (a custody carve-out, often PUBLIC, curable by production/remand). It does NOT cure classified/state-secrets material (absolute privilege; no §6103(h)(4)(A) analog) — for that slice propose de-novo/remand so the agency cannot both withhold AND win on a presumption of regularity.

## Headline numbers
| Metric | Value | Source (verified) |
|---|---|---|
| IRS opinions in augmentation corpus | 46 | `irs_legal_issue/extractions.jsonl` (direct read) |
| On-point record-scope opinions | 5 `scope_standard_of_review` | direct count |
| On-point abuse-of-discretion-merits opinions | 3 | direct count |
| IRS WB wins requiring §6103 protective order | all (5 of 8 opinions cite §6103) | augmentation `cites_6103` flags |
| Covered statutes enforced by OFAC/DOJ (not FinCEN) | 3 of 4 (IEEPA/TWEA/Kingpin) | NPRM (a)(3)/(a)(11); FinCEN enforcement-authority limits |

## STATUS
Filing copy: `02_record_exclusions_comment_FILING.md`. All three comparator points are verified: (1) all 8 IRS comparator holdings verified vs primary/authoritative sources (145 T.C. No. 8 "cannot unilaterally decide … record"; 147 T.C. No. 3; 769-16W 159 T.C. No. 2 remand; Rogers 157 T.C. No. 3 abuse-of-discretion; Berenblatt 160 T.C. No. 14; plus Kasper 150 T.C. / Van Bemmelen 155 T.C. No. 4 / 972-17W 159 T.C. No. 1); (2) SEC comparator checked (17 CFR 240.21F-13/21F-12) and dropped as non-essential/ambiguous (SEC's appeal record is also agency-curated — not a clean "does better" contrast); (3) counter-case penalties confirmed (Capital One $390,000,000 FinCEN BSA 2021; TD Bank ~$1.3B FinCEN). Spine = (g)(2)/(g)(3) text + NPRM p.45 OFAC concession + 3-of-4-statutes-OFAC/DOJ, anchored to the verified index.
>
> The headline claim's "often turns on" is stated as a STRUCTURAL category ("sanctions + blended actions") rather than an observed frequency. Comparator transferability is narrow: the IRS line is a valid same-standard dynamic analogy for FinCEN's OWN-file exclusions, but for the other-agency carve-out it is a RULE-DESIGN argument (background APA completion would NOT reach truly other-agency-held files), which strengthens the "rule must fix it" framing.

## Open questions for the analysis phase
- Empirical frequency of OFAC/DOJ-dependent covered actions vs FinCEN-held BSA actions (no denominator exists yet — zero awards).
- Whether a Court of Appeals on direct review has any supplementation/remand lever absent rule text providing one (background APA completion does not reach truly other-agency-held files).
- Primary-source confirmation of the SEC denial-order comparator (§21F(f) / 17 CFR 240.21F-13).
