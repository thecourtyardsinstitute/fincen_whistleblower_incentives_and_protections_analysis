# Thread: FinCEN's flat 120-day insider wait (§1010.930(c)(5)(iii)) should be an enabling exception, not a hard eligibility gate

> Comment thread for the FinCEN NPRM "Whistleblower Incentives and Protections" (91 FR 16328).
> Anchored to the VERIFIED `context/src/nprm_section_index.md` + the NPRM PDF.

## Problem
- **NPRM provision:** `31 CFR 1010.930(c)(5)(iii)` — "Certain individuals who obtain information from internal audit and compliance programs." Codified text at NPRM PDF p.92 (FR printed p.16377–78); discussion p.24–25 (FR p.16335–36); RFC hook §IV #4 (PDF p.47).
- **What it proposes / the design choice:** A whistleblower **must wait at least 120 calendar days after *obtaining* the information** before reporting to FinCEN, on pain of ineligibility, if she is **(A)** an officer/director/trustee/partner — or learned the information through the entity's processes for identifying/reporting/addressing violations — or **(B)** an employee whose principal duties involve **audit or compliance** (or an individual at a retained audit/compliance firm).
- **Why it is contestable:** The codified paragraph **ends at (A)/(B) with no proviso** — the next paragraph is (iv) "Other bases for ineligibility." There is **no injury, no impede-investigation, and no already-reported escape valve** in the rule text. It is a hard, flat eligibility gate. FinCEN's own **RFC #4** concedes the gap, asking whether these categories should ever be eligible *without* the wait when needed to prevent injury / impeding.

## Why it harms (the mechanism)
- **Who is harmed / which objective:** The internal audit/compliance staff and senior insiders best positioned to see and stop violations — and the program objective of timely interdiction. Uniquely to FinCEN's covered statutes (BSA / **IEEPA** / **TWEA** / **Kingpin**, per §1010.930(a)(4)), the harm of delay is **asset dissipation / fund flight**, not just a stale evidence trail.
- **How the design produces the harm:** The clock runs from when the insider **obtained** the information, not from when she reported internally. So the rule **hands a concealing institution a guaranteed four-month head start** to retaliate against the reporter and, in sanctions/terrorist-financing matters, to **move designated-party funds out of reach** — and it tells exactly the right people to sit on the information.

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| No categorical insider bar in SEC practice | `02build/wb.db` `sec_claimants` (N=1,162) | 10 "barred" = all `frivolous_bar` (21F-8(e)); 0 insider-status bars. `denial_category` NULL for 405 rows → taxonomy is a floor |
| Insiders/compliance discussed in award orders | `sec_claimants.factor_*_present` | **present = order's reasoning DISCUSSED the 21F-6 factor, NOT applied** — re-caveated |
| FinCEN provision + RFC #4 | `context/src/nprm_section_index.md` + NPRM PDF p.92, p.47 | VERIFIED |
| SEC comparator 21F-4(b)(4)(iii)/(v)/(vi) | 17 CFR 240.21F-4 (Cornell LII verbatim) | |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **SEC does it this way:** 17 CFR 240.21F-4(b)(4)(iii) presumptively EXCLUDES officer/director/compliance/audit information from "original information" — but (b)(4)(v) **RESTORES eligibility via THREE disjunctive exceptions**: (A) reasonable basis disclosure is necessary to prevent **substantial injury**; (B) reasonable basis the entity will **impede an investigation**; (C) **120 days** elapsed since the WB **provided the information internally** (audit committee / CLO / CCO / supervisor). (b)(4)(vi) is a derivative carve-out.
- **The outcome that resulted:** No SEC claimant (0/1,162) is barred for insider/compliance/audit status; the only categorical bars (10, ~0.86%) are repeat-frivolous-application bars under 21F-8(e). An at-risk SEC compliance officer can report **Day 1** under (v)(A).
- **So FinCEN's choice implies:** an identically-situated FinCEN whistleblower must wait the **full 120 days regardless** — a structure harsher than the SEC analog, with no immediate escape valve, and a clock that runs from *obtaining* (not internal reporting).

## The fix (specific, superior, evidenced)
- **Proposed change:** Recast (c)(5)(iii) as an **enabling exception**, not a gate. An (A)/(B) insider is eligible if **any** of: (i) reasonable basis reporting is necessary to prevent **substantial injury / imminent harm** (mirror SEC (v)(A)); (ii) reasonable basis the entity will **impede an investigation** or is acting in **bad faith** (mirror SEC (v)(B)); or (iii) **120 days elapsed since internal reporting** (run the clock from the internal report, as SEC does — not from obtaining). Plus: **waive the wait entirely for IEEPA/TWEA/Kingpin (sanctions/terrorist-financing) tips**, where delay uniquely enables fund flight.
- **Why superior:** preserves FinCEN's stated rationale (give strong internal programs first crack) for the ordinary case while closing the gate's national-security failure mode — precisely the structure **RFC #4 invites**.
- **Evidence it works:** SEC's exception-with-escape-valves structure, in force, produces zero insider-status bars and routes insiders to discretionary 21F-6 factors at award time rather than excluding them.

## STATUS
**Filing copy: `02_120day_comment_FILING.md`.** SEC 17 CFR 240.21F-4(b)(4)(iii)+(v) verified VERBATIM (Cornell LII) — status exclusion + three disjunctive escape valves (A injury / B impede / C 120 days from INTERNAL REPORTING). DB reproduced byte-for-byte: SEC barred 10 = all frivolous_bar, 0 insider-status bars (0/1,162), denial_category NULL 405. The factor_*_present participation stats (extraction artifact) are OMITTED from the filing; comment rests on the verbatim text contrast + 0-insider-bars.
>
> **Comment-ready (DB-light; design + comparator backbone).** Structural/comparator claims (1, 4) rest on primary regulatory text. The "no categorical insider bar" claim holds literally, but the *surrounding* "SEC is insider-blind" framing is too strong — SEC DOES apply a status exclusion (21F-4(b)(4)(iii)) WITH three escape valves; what it lacks is FinCEN's flat 120-day WAIT. The "large paid share" participation stat (93/149/83 of 338) is an extraction artifact — `factor_*_present` fires on the boilerplate 21F-6 factor-list recital, not on applied findings; it is re-caveated and demoted to "these populations appear and are paid," not a causal/clean census. Load-bearing anchors: NPRM PDF p.92 + p.47 (verified); 17 CFR 240.21F-4 (Cornell LII). DB role: corroborating, descriptive, not causal.

## Open questions
- Quantify the obtaining-vs-internal-reporting trigger asymmetry.
- Harden the sanctions-waiver fix with OFAC enforcement-timeline / asset-movement evidence.
- Cross-program evidence the gate discourages the internal reporting it claims to encourage (SEC 34-104139 "loophole" warning).
- Distinguishing "factor recited in 21F-6 enumeration" vs "factor found to apply" is required to rescue any participation-rate statistic.
