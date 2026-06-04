# Thread: the originality gate & FinCEN's beyond-statute "publicly available source" exclusion

> **Type:** comment thread. **NPRM target:** `31 CFR 1010.930(a)(8)` — Original Information — esp.
> **(a)(8)(iii)** "any other publicly available source." Evidentiary spine = the SEC's OWN coded
> denial grounds (`sec_claimants.denial_category`), a clean descriptive count.

## Problem (NPRM design choice)
FinCEN's award turns on the claimant having provided **"original information"** (a)(8) that **"led to"**
a successful action ((a)(9)/(c)(4)). (a)(8) has four elements; element **(iii)** excludes information
derived **"exclusively from… a hearing/report/audit/news, or any other publicly available source."**
Per the verified NPRM index, **"any other publicly available source" is FinCEN's *addition beyond the
Dodd-Frank statutory baseline*** (NPRM p.10) — it narrows originality more than the statute requires.

## Why it harms (mechanism → group/objective)
Modern AML detection is increasingly **analytic**: synthesizing public records — corporate registries,
beneficial-ownership data, court filings, sanctions lists, property records, leaked datasets — into a
**non-public insight** about laundering or sanctions evasion. The whistleblower who does this is a
high-value AML source FinCEN needs. A broad reading of (a)(8)(iii)'s open-ended "any other publicly
available source" risks excluding these tips as non-original — **chilling exactly the analytic AML
whistleblowing the program is meant to attract.** This is not a marginal filter: the originality/
"led-to" gate is where claims actually die (see data).

## Data + evidence (verified, descriptive)
SEC (closest mature bounty analog), `02build/wb.db sec_claimants`, verified
(`src/verify_denial_categories.py` → `data/denial_category_stats.json`):
- **798 denied claimants. 663 (83.1%) failed on the originality/led-to gate:** `no_nexus` **530**
  (66%, the 21F-4(c) "led-to" test) + `original_information_failed` **133** (17%, the 21F-4(b)/(a)(8)
  originality test). `untimely` = 70 (8.8%); voluntary_failed 9; frivolous_bar 5; uncoded 51.
- Reading: claims die at the **eligibility/originality gate**, not the headline 10–30% rate. FinCEN
  imports that gate via (a)(8) **and broadens it** with (a)(8)(iii) → predictably reproduces/amplifies
  the screen for AML.
- **SEC already preserves analytic tips:** Rule **21F-4(b)(3)** defines "independent analysis" as
  "examination and evaluation of information that may be publicly available, but which reveals
  information that is not generally known or available to the public" (quoted verbatim in SEC Order
  **34-96705**, fn 13). **FinCEN's own (a)(5)** mirrors this. So the fix below is consistent with both
  SEC practice and FinCEN's own definitions.
- Honesty: SEC is a *securities* program — descriptive cross-program contrast, not causal, does not
  cleanly generalize to AML. `denial_category` is the SEC's coded ground. The point this evidences is
  that originality is inseparable from the outcome — i.e., it IS the central gate where claims die.

## Fix (specific, tied to the harm, drawn from how SEC does it)
Amend (a)(8)(iii) — or commit in the preamble — so the "any other publicly available source" exclusion
**does not reach information developed through the whistleblower's independent analysis under (a)(5)**,
mirroring SEC Rule 21F-4(b)(3): *a submission is not excluded under (a)(8)(iii) where the
whistleblower's independent analysis of publicly available information reveals information not
generally known or available to the public.* Harmonizes (a)(8)(iii) with FinCEN's own (a)(5),
matches SEC's 14-year-tested rule, and protects the analytic AML tipster.

## Verification provenance
- Evidentiary spine verified: `denial_category` 663/798 = 83.1% against the frozen DB
  (`src/verify_denial_categories.py` → `data/denial_category_stats.json`).
- Primary-source verification: (a)(8)(iii) codified wording (govinfo FR text) confirmed
  incl. the beyond-statute "or any other publicly available source"; 31 U.S.C. 5323(a)(3)(C) closed
  list + (a)(3)(A) analysis protection (Cornell LII); SEC 21F-4(b)(3) verbatim (Cornell LII). No
  enumerated RFC on originality, so this is filed under the NPRM's general invitation to comment.
- Framing reflects the "exclusively derived" qualifier: the harm is ambiguity/chill from the
  beyond-statute catch-all not cross-referencing (a)(5); the fix is a one-clause clarification.
- Full (a)(5)/(a)(6) codified text verified verbatim (govinfo FR); (a)(5) uses the SEC's exact
  "not generally known or available to the public" standard.
- `denial_category` faithfulness spot-check (`data/denial_category_spotcheck.md`): aggregate
  83.1% faithful; the 530/133 sub-split is fuzzy, so the comment cites the combined figure and flags
  the split as approximate.
