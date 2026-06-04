# 04 — Corpus-wide coverage: the 90-day clock is operative in 64 of 798 (not 40)

> Follow-up to `03_untimely_ground_breakdown.md`. Built 2026-06-01.
> Scripts (read-only over frozen `wb.db`): `src/coverage_export.py` →
> `data/coverage_candidates.jsonl`; `src/coverage_consolidate.py` →
> `data/coverage_operative.json` + `.jsonl`. Cross-checked by the `sec-90day-coverage`
> LLM read of each candidate's order text.

## The question (raised on review)
Does the timeliness analysis cover **all** orders? The filed comment's "40 of 798" came
from `03`, which read only the **70** denials the frozen schema pre-labels
`denial_category='untimely'`. But the 90-day Form WB-APP clock (Rule 21F-10(b), the direct
analog of NPRM §1010.930(d)(1)) can be an operative ground in denials the coder filed under
**other** categories. If so, "40" understates the realized cost.

## Method (cheap prefilter → LLM read → deterministic confirm)
1. **Prefilter** (`coverage_export.py`): regex-scan the `denial_reason_text` of **all 798**
   denied claimants for 90-day language → **74 candidates** (42 in the `untimely` bucket +
   **32 outside** it: 15 `original_information_failed`, 13 `no_nexus`, 1 `frivolous_bar`, 3 NULL).
2. **LLM read**: each candidate's order text was read and
   adjudicated whether the 90-day clock is an *operative* (sole or stacked) denial ground →
   **63 operative**.
3. **Deterministic confirm** (`coverage_consolidate.py`): a strict operative-phrase regex over
   the candidates, plus a hand-read of each new ID → reproduces **24** operative orders outside
   the bucket. Each of the 24 carries explicit WB-APP-deadline language (e.g. claimant 2773:
   "failed to submit … on Form WB-APP within ninety (90) days"; 1998/2026/2111/2521: "submitted
   an untimely award application because [the claimant] failed to submit … within ninety (90) days").

## Result

| Source of operative orders | N | basis |
|---|---:|---|
| `untimely`-labeled bucket (the `03` count) | **40** | hand-verified (`denial_ground_extraction.py`) |
| **Outside the bucket** (label missed) | **+24** | strict-regex + hand-read, 2026-06-01 |
| **Corpus-wide floor** | **64 of 798 (~8.0%)** | |

The 24 new ones are **stacked denials** — the claimant was turned away both on a causation
ground *and* for filing the award application late — so the `untimely` label, which records only
one ground per claimant, never counted them. Internal consistency check: the 42 in-bucket
candidates yield exactly the **40** of `03` (the 2 dropped are context-only quotes), and the LLM
pass (63) and the deterministic floor (64) agree to within one.

## Effect on the comment
The argument **strengthens**: the clock's realized cost is **64**, not 40 — and it is still a
floor (`denial_reason_text` is capped at 1500 chars; the public orders carry no filing dates).
The filed comment now states "64 of 798 … about 8 percent," explains the 40 + 24 composition,
and flags it as a conservative, descriptive floor.

## Caveats (do not regress)
- **Floor, not census.** 1500-char truncation means a 90-day ground stated later in a long order
  is invisible; 64 is therefore a lower bound.
- **Strict regex under-counts the bucket** (finds 29 of the 40) because waiver-doctrine orders
  state the ground as "beyond the claimant's control" rather than the literal "ninety days"; the
  hand-verified 40 is authoritative inside the bucket. The 24-outside figure is what the strict
  regex adds on top, and it is itself a floor.
- **Descriptive, not causal.** No tip/NoCA/filing timestamps exist in the DB.
