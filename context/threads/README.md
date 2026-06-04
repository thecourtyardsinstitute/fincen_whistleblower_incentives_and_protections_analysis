# threads/ — one folder per filed comment

Each thread is **one comment** on FinCEN's NPRM ("Whistleblower Incentives and Protections," 91 FR 16328; comment deadline **2026-06-01**), together with the self-contained analysis behind it. Everything needed to reproduce a comment's numbers lives in its folder.

## Layout (every thread looks like this)
```
threads/<topic>/
├── 00_problem.md      # the anchor: the NPRM problem, where the data lives, the argument
├── 01_<topic>.md, …   # findings / analysis docs, numbered in order
├── 02_<topic>_comment_FILING.md   # the filed comment (Markdown source)
├── Courtyards_Institute_FinCEN_<topic>_comment.pdf   # the rendered comment
├── src/               # scripts that build the analysis (query wb.db, run stats)
├── plt/               # plots
└── data/              # data outputs, incl. thread-scoped derived fields (JSONL/CSV)
```

## Rules
- **The database (`02build/wb.db`) is FROZEN.** Read it; never write to it. All new analysis and any derived fields live **inside the thread folder** (`src/`, `plt/`, `data/`), never as new columns on the core schema.
- **Thread-scoped augmentation.** New fields/labels derived from the source documents (e.g. "is this an AML case?", a denial-reason category) are written to that thread's `data/` as JSONL/CSV — keeping the core canonical and each thread self-contained. Worked examples: [`_augmentation/`](_augmentation) (CFTC mixed-outcome resolution, IRS legal-issue coding).
- The comment Markdown is rendered to PDF by [`../src/render_comment_pdf.py`](../src/render_comment_pdf.py), which applies the standardized front/back matter.

## The taste bar (every comment hits all four)
1. **Specific NPRM problem** — name the section/wording/design; cite `31 CFR 1010.930(x)` precisely.
2. **Why it harms** — the mechanism: which group or program objective, and *how*.
3. **Data + evidence** — the comparative database, agency annual reports, case data, the analysis here; quantified and sourced.
4. **Specific superior fix** — concrete, tied to the harmed group/objective, with evidence (usually: how another program already does it).

**Throughline:** NPRM design choice ↔ how existing programs (SEC/CFTC/IRS/FTC/DOL) made that choice ↔ the outcomes that resulted.

## Before reading a thread
- Read the relevant section of [`../src/nprm_section_index.md`](../src/nprm_section_index.md) first — the rule is one section (`31 CFR 1010.930`, subsections (a)–(h)) and provisions interlock, so a one-line read misleads.
- The database is descriptive evidence; treat any external statistic as a lead to verify against its primary source.

## The comments

| Thread | Provision | In brief |
|---|---|---|
| `fincen_90day_window_no_goodcause` | (d)(1) | Add good-cause tolling (cf. SEC Rule 21F-8(a)) + a duty to notify identified tipsters; the exception-free clock forfeits earned awards. |
| `fincen_120day_compliance_wait` | (c)(5)(iii) | The 120-day internal-compliance wait has no imminent-injury / already-reported escape valve. |
| `fincen_conviction_only_bar` | (c)(5)(i)(B) | Endorse but narrow the conviction-based eligibility bar. |
| `fincen_discretionary_aggregation` | (a)(3)(iii) | Aggregate related actions by rule, as SEC does, rather than by discretion. |
| `fincen_irs_mandatory_vs_discretionary` | (g)(1) | Make the award amount reviewable (cf. CFTC §165.13(a)); IRS's discretionary track pays far less per claimant than its mandatory track. |
| `fincen_irs_gatekeeping_opaque_denials` | (b)(2),(g) | Require a brief written statement of reasons per denial; define "reasonable time." |
| `fincen_no_noca_unreviewable_gate` | (d)(1),(g) | The Notice-of-Covered-Action posting operates as an unreviewable eligibility gate. |
| `fincen_fund_deferred_prioritization` | (e)(5) | Prioritize and time fund payouts so deferred awards are not indefinitely delayed. |
| `fincen_anti_impeding_21f17` | (f)(4) | Give the anti-impeding provision enforcement teeth (cf. SEC Rule 21F-17 practice). |
| `fincen_attorney_client_privilege_rfc10` | (c)(5)(iv)(A)(1) | The attorney-client-privilege exclusion (RFC #10); the IRS anonymity regime as the comparator. |
| `fincen_appeal_record_exclusions` | (g)(2),(g)(3) | The review record excludes other-agency-held and BSA-reported materials → review on an incomplete record. |
| `fincen_originality_publicsource_gate` | (a) | The originality / public-source eligibility gate. |
| `fincen_redaction_transparency` | (g) | Award-determination redaction practice and what it hides from the public record. |
| `fincen_voluntary_routine_exam` | (a) | The voluntariness exclusion for information arising from a routine examination. |

---
*(`_TEMPLATE/` — copy it to start a new thread. `_augmentation/` — thread-scoped derivation working folders, not comments.)*
