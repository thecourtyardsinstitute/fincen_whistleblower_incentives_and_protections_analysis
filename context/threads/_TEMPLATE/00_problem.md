# Thread: <Title — the comment in one line>

> Copy this folder to `threads/<agency>_<topic>/` to start a new comment. Fill every section.
> Read `context/src/nprm_section_index.md` + apply its NPRM ground-truth corrections BEFORE writing. Re-verify every stat vs a primary source (see `taste.md`).

## Problem
- **NPRM provision:** `31 CFR 1010.930(<subsection>)` (FR page <p>). Quote the specific wording/design at issue (a few words).
- **What it proposes / the design choice:**
- **Why it is contestable:**

## Why it harms (the mechanism)
- **Who is harmed / which program objective:**
- **How the design produces the harm (causal mechanism, spelled out):**

## Where the data lives
| Evidence | Table / file | Coverage / caveat |
|---|---|---|
| <e.g. SEC award %> | `02build/wb.db` `sec_claimants.award_pct_*` | redaction caveat |
| <comparator program> | `context/schema/<agency>.md` + DB | |
| <agency annual stat> | annual report (cite) | verify vs primary |

## Comparative throughline (NPRM design ↔ existing-program design ↔ outcome)
- **SEC / CFTC / IRS / DOL do it this way:** …
- **The outcome that resulted:** …
- **So FinCEN's choice implies:** …

## Analysis plan (what scripts in src/ will do)
- `src/<script>.py` → queries `wb.db` (read-only) / runs the stat → outputs to `data/` + `plt/`.
- Thread-scoped LLM augmentation (if needed): `data/<name>.jsonl` via the `llm-extract-pdf-fields` skill (NOT the main schema).

## Planned LLM augmentations (in this thread's data/, not main DB)
- `data/<name>.jsonl` (fields: …) — why this thread needs it: …

## The fix (specific, superior, evidenced)
- **Proposed change to the provision:**
- **Why it is superior, tied to the harmed group/objective:**
- **Evidence it works (which program already does it + its outcome):**

## Headline numbers
| Metric | Value | Source (verified) |
|---|---|---|

## Open questions for the analysis phase
-
