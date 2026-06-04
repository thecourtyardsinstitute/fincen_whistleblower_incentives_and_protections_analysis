# context/ — reference material for the FinCEN whistleblower comment project

This folder holds everything you need to understand the project, the data, and the rule — and to do the analysis. It's organized so a human can ask conversational questions ("how does the SEC program work?", "what's the bias in the IRS data?", "what does the NPRM say about award caps?") and find the answer fast.

## What's here

| Folder | What it holds | Go here when you want… |
|---|---|---|
| **`schema/`** | Per-agency source-of-truth docs (`sec.md`, `cftc.md`, `irs.md`, `ftc.md`, `dol.md`) + `00_methodology.md` | how each program works, what data we have on it, how it's shaped in the DB, and its bias/caveats |
| **`src/`** | Primary sources: the NPRM itself (`nprm_91fr16328.pdf`) and a section-mined map of it (`nprm_section_index.md`) | to read the actual rule |
| **`pipeline/`** | How the data pipeline / scrapers work (`00_work_order.md`) | engineering/provenance questions about how the DB was built |
| **`threads/`** | The research threads — **one folder per Notice-and-Comment comment**, each self-contained with `00_problem.md` + `src/` + `plt/` + `data/`. See `threads/README.md` for the convention. | to do or read analysis for a specific comment |

## The data

The frozen comparative database is at **`02build/wb.db`** (SQLite). It is the canonical, FROZEN source — read it, never write to it. New analysis and any derived fields live inside a thread's `data/` folder, never as new columns on `wb.db`. The 5 programs: **SEC** & **CFTC** (bounty programs, richest data), **IRS** (§6103-constrained — only Tax Court opinions are public), **DOL** (anti-retaliation, no bounty — the biggest corpus), **FTC** (no whistleblower program — the control group).

## The NPRM

The rule under comment is FinCEN's "Whistleblower Incentives and Protections," **91 FR 16328**, codified as a single section: **31 CFR 1010.930** (subsections (a)–(h)). Comment deadline **2026-06-01**. Read the relevant subsection in `src/nprm_section_index.md` (and the full PDF) before commenting — provisions often interlock, so one-line reads mislead.

## The comment taste bar

Every comment-thread should: (1) name a **specific** NPRM problem (section/wording/design), (2) argue **why it harms** a group or program objective, (3) back it with **data + evidence**, (4) propose a **specific superior fix** — ideally drawn from how SEC/CFTC/IRS/DOL already handle it. Throughline: *NPRM design choice ↔ how existing programs made that choice ↔ the outcomes that resulted.*

## Data-foundation status (read before writing comments)

Standing rules for how to use the data correctly:
- **Magnitudes/scale come from the aggregate layer, not the case corpora.** Tip volumes, award totals, Rule 21F-17 counts → `sec_annual_stats` (FY2016-2025); IRS award totals/claims → `irs_annual_stats`; sanction denominators are **not in the DB** (redacted) → source to agency reports / primary law. The case corpora (`sec_claimants`, `cftc_claimants`, `oalj_decisions`, `irs_opinions`) are **descriptive** (distributions, denial taxonomies, win/loss shapes), **causal-by-analogy only**.
- **DB field provenance.** OALJ `remedies_json` is regex-derived from each decision's disposition and is approximate for prevailing-row remedy detail — verify against the decision PDF for any load-bearing remedy figure.
- **Sanctions denominators are not in the DB** (redacted at source) → source them to agency reports / primary law, never infer them from the case corpora.

The list of comments is in `threads/README.md`.
