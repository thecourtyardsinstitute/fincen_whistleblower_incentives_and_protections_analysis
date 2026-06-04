# CFTC mixed-claimant per-claimant outcome augmentation

Self-contained augmentation that splits the blanket `outcome='mixed'` label on
`cftc_claimants` into true per-claimant outcomes (`awarded` / `denied`) for the
30 "Granted; Denied" CFTC whistleblower orders the upstream singular-claimant
regex could not split (plural-list denials such as *"the claims of Claimant 3,
Claimant 4, and Claimant 5 are denied"*).

Outputs live ONLY here, under `threads/_augmentation/` — the canonical `wb.db`
schema is **not** modified by this task (frozen-main-DB rule). The loader is
written and dry-run-validated but deliberately **not applied** to `wb.db`.

## Result (every number is real, from `resolve.py` over `02build/wb.db`)

- **30** CFTC orders carry `outcome='mixed'` claimant rows; **93** mixed ROWS total.
- **93 / 93 rows processed.** Of those:
  - **29 awarded**
  - **50 denied**
  - **14 ambiguous** (kept `mixed`, flagged with a reason — never guessed)
- **79 rows confidently resolved** (29 awarded + 50 denied) across **21 of 30
  orders fully resolved** (zero ambiguous); the other 9 orders contributed the
  14 ambiguous rows.
- Confidence on the 79 resolved rows: **43 high, 36 medium**. (Medium = the
  claimant's grant/deny is implied by a sole-grant + order-level "Granted;
  Denied" verdict, or stated in the CRS section / a catch-all "all other claims
  are denied" rather than an individually-named final ORDERED clause.)

There are **no duplicate or NULL-collision rows** among the 93 mixed rows
(verified: `has_dup=false` for all 30 orders, `_recount.json`). 91 distinct
claimant numbers + 4 generic `num=null` single-claimant rows… actually: 89
numbered mixed rows + 4 `num=null` rows = 93 (the 4 null rows are the generic
single-claimant orders below).

### Why the 14 ambiguous (the honest residue, surfaced not guessed)
| # | order | claimant | reason |
|---|---|---|---|
| 4 | `18-WB-01`, `Docket No. 3`, `Docket No. 4`, `Docket No. 5` | generic `Claimant` (num=null) | **Upstream roster-parse defect**: the order internally grants an "Applicant"/`Claimant #4` and denies others, but the DB collapsed the whole order into ONE generic `Claimant` row with no number (and the denied party is redacted). A single conflated row cannot carry a per-claimant binary outcome. |
| 1 | `26-WB-02` | Claimant 3 | Order grants C2, denies C1 (already `denied` in DB); **C3 is not named** in the operative ORDER. |
| 1 | `No. 21-WB-07` | Claimant 2 | OCR-garbled single-claimant order: C1 awarded across actions, State-Regulator portion denied. The DB's 2nd row (C2) is **never separately adjudicated** in the text. |
| 1 | `No. 22-WB-01` | Claimant 3 | Order grants C1,C2 and explicitly denies C4; **C3 not named**. |
| 2 | `No. 22-WB-02` | Claimant 3, 4 | Order grants only C1,C2 ("for a total of"); **C3,C4 not named** in the operative ORDER. |
| 1 | `No. 22-WB-04` | Claimant 17 | Order grants {2,3,4,6}, denies {1,5,7,8} + CRS denies C9; **C17 appears ONLY in the caption** — its outcome is stated nowhere (verified against the real PDF). |
| 3 | `No.26-WB-01` | Claimant 3, 4, 7 | Order grants {1,6}, denies {2,5}; **C3,C4,C7 not named** in the operative ORDER. |

Each ambiguous row keeps `outcome='mixed'` and carries a `parse_warning`. These
are genuine evidentiary gaps (redaction, unnamed claimants, OCR loss, upstream
roster collapse) — not parser laziness — so they are surfaced for human review
rather than guessed.

## Method (consensus-ladder, deterministic-by-agreement)

Principle for CFTC: the JSON `results` field is the canonical order-level
outcome — trust it; the per-claimant outcome is only refined on mixed orders:

1. **Read every disposition.** All 30 operative ORDER blocks were extracted from
   `cftc_orders.raw_text` (`_show_operative.py`, `_deepdive.py`, `_hard.py`) and
   read in full — the "`it is hereby ORDERED ... By the Commission`" block, plus
   the CRS recommendation section where the final ORDER omits a claimant.
2. **Transcribe grant/deny sets per order** into `resolve.py:DISPO`, each with a
   verbatim `evidence_quote`. Heterogeneity handled (all observed in the real
   data): plural deny lists; `"All other claims are hereby denied"` (24-WB-07);
   sole-grant + Granted;Denied → remaining denied (medium conf); CRS-section
   denials (22-WB-04 C9; medium); numbering gaps (`{1,2,3,5}`, `{1..9,17}`);
   generic single `Claimant` rows; caption-only claimants (22-WB-04 C17).
3. **Deterministic coverage gate = the verification rung** (`validate.py`):
   grant ∩ deny must be empty; every mixed `claimant_number` must be in
   grant / deny / explicit `ambiguous`; every *high-confidence* assignment's
   `Claimant N` token must actually appear in `raw_text` (OCR `|`→`1`
   normalized). The gate currently reports **PROBLEMS=0** ("ALL_CLEAN").
   Anything the gate can't cover falls to `ambiguous` — it never invents an
   outcome.

### PDF validations (2 real orders, opened with PyMuPDF, char-for-char)
- **`No._25-WB-01.pdf`** — operative ORDER reads verbatim: *"it is hereby
  ORDERED that Claimant 1 shall receive an award… It is further ORDERED Claimant
  2 shall receive an award… It is finally ORDERED that the claims of Claimant 3,
  Claimant 4, and Claimant 5 are denied."* → C1,C2 awarded; C3,C4,C5 denied.
  **Matches the resolved rows exactly.**
- **`No._22-WB-04.pdf`** (12 pp) — operative ORDER: *"…ORDERED that Claimant 2,
  Claimant 3, and Claimant 6 each shall receive an award… and Claimant 4 receive
  an award… and it is further ORDERED that the claims of Claimant 1, Claimant 5,
  Claimant 7, and Claimant 8 are denied."* → {2,3,4,6} awarded, {1,5,7,8} denied
  (matches). CRS section: *"The CRS also determined to deny the award
  applications of Claimant 1, Claimant 5, Claimant 7, Claimant 8, and Claimant 9
  … Claimant 9 withdrew claim for award…"* → C9 denied (matches, medium). The
  PDF mentions **Claimant 17 only in the caption** with no adjudication —
  **this PDF check is what caught and corrected an earlier over-reach** (C17 had
  been tentatively marked denied; it is now correctly `ambiguous`).

Award % / $ are intentionally NOT extracted (mostly redacted; out of scope for
the outcome split, and no numeric is invented where the order does not state it).

## Files

| File | What it is |
|---|---|
| `cftc_mixed_resolved.jsonl` | **Primary output.** One row per mixed claimant: `order_source_id, claimant_id, claimant_label, claimant_number, prior_outcome, resolved_outcome ∈ {awarded,denied,ambiguous}, evidence_quote, confidence ∈ {high,medium,low}, method, parse_warning`. (93 lines.) |
| `cftc_mixed_resolved.csv` | Same content as CSV (94 lines incl. header). |
| `load_into_db.py` | **Loader — written, NOT run against main DB.** DRY-RUN by default; `--apply` (human-authorized) UPDATEs `cftc_claimants.outcome` keyed on `claimant_id`, guarded to only rewrite rows still `='mixed'`, backing up priors to `_cftc_mixed_outcome_backup`. Skips `ambiguous`. Dry-run = 79 planned, 14 skipped, 0 guard errors. |
| `resolve.py` | The resolver: `DISPO` (per-order grant/deny/ambiguous + evidence quotes) → coverage gate → emit JSONL/CSV/audit. Re-runnable. |
| `validate.py` | Independent gate-checker: coverage, disjointness, null-under-non-generic, and `Claimant N` token presence for high-conf rows. Verdict in `_validate_verdict.txt` (PROBLEMS=0). |
| `_audit.json` | Per-order audit: parsed grant/deny/ambiguous sets + warnings. |
| `_resolve_summary.json` / `.txt` | Run summary + the full ambiguous list. |
| `_recount.json` | Authoritative per-order mixed roster (ids, claimant numbers, dup check). |
| `_pdfval.txt`, `_v22.txt` | Captured PyMuPDF text for the 2 PDF validations. |
| `_show_operative.py`, `_deepdive.py`, `_hard.py` | Disposition-text locators (raw_text → operative ORDER block). |

## Reproduce
```
python resolve.py                 # regenerate cftc_mixed_resolved.{jsonl,csv} + audits
python validate.py                # independent gate-check -> _validate_verdict.txt (PROBLEMS=0)
python load_into_db.py            # DRY-RUN (read-only) preview of the DB update
python load_into_db.py --apply    # human-authorized commit into wb.db (NOT done here)
```

## Provenance / verification
- DB: `02build/wb.db` (clean backup at `02build/_wb.db.bak_postFTC_preSECaward`,
  untouched). Main DB confirmed **untouched** post-task: `cftc_claimants` still
  has 93 `mixed` rows and no `_cftc_mixed_outcome_backup` table.
- PDFs read with PyMuPDF (`fitz`) directly from `01grab/cftc/pdfs/`.

## Known data limitations
1. **Upstream roster-collapse defect**: `18-WB-01`, `Docket No. 3/4/5` each have a
   single generic `Claimant` (num=null) row for an order that internally names
   multiple claimants. The CFTC `parse.py` claimant-splitter collapses these
   orders into one row rather than expanding to per-claimant rows; until that is
   fixed, their outcomes are not resolvable. (These 4 are the bulk of the
   irreducible ambiguity here.)
2. **Caption-only claimant 17 in `22-WB-04`**: it is unclear whether the DB row
   for C17 should exist at all — it is never adjudicated in the public order.
3. When `load_into_db.py --apply` is run, the CFTC `mixed` bucket drops from 93
   to 14 (the ambiguous remainder), and `awarded`/`denied` gain 29/50.
