# 01grab/irs — IRS §7623 whistleblower scraper (engineering)

One-line purpose: ingest case-level **U.S. Tax Court opinions** that litigate IRC §7623 whistleblower claims (the only public individual-level signal, since §6103 bars publishing individual awards) plus **program-aggregate annual statistics**, and write them to `wb.db`.

For the data semantics, biases, §6103 constraint, schema column meanings, and known data-quality caveats (e.g. the `outcome` column is **not** analysis-grade), read **`context/schema/irs.md`** — this file documents only how the scraper works.

## Sources

| Source | URL | What it yields |
|---|---|---|
| CourtListener REST API v4 | `https://www.courtlistener.com/api/rest/v4/search/?q=whistleblower&type=o&court=tax` | Tax Court opinions mentioning "whistleblower" (PDFs from `storage.courtlistener.com`). ~half are non-§7623 incidental cites and get filtered. No auth required. |
| TWLF (Tax Whistleblowers Legal Forum) | `https://twlfusa.com/ustaxcourtcases` | Attorney-curated significant opinions + a written "Holding" summary per case; PDFs at `twlfusa.com/s/*.pdf`. |
| IRS Publication 5241 | `irs.gov/pub/irs-pdf/p5241.pdf` (current) + `irs.gov/pub/irs-prior/p5241--YYYY.pdf` (historical) | Annual Report to Congress; Table 1 aggregate awards/proceeds with §7623(a)/(b) split. |

## Module pipeline

| Module | What it does |
|---|---|
| `courtlistener.py` | Paginate the CL search (cursor `next`), dedupe by `cluster_id` then `(normalized_docket, dateFiled)`, normalize each result, set a provisional `is_whistleblower_cl` flag (W-suffix / caseName / cover-text signal). No fallback chain — a CL failure raises. |
| `twlf.py` | GET the static TWLF page, BeautifulSoup-parse every `*.pdf` anchor and its surrounding text into docket / petitioner / date / citation / holding. Raises if 0 cases parse (structure-change guard). |
| `tax_court_parse.py` | Cover-page-anchored field extraction: docket (first 1000 chars, all suffixes W/L/R/P/S/X), petitioner (3-tier caption regex: anonymized-WB / slip-opinion / bound-Reports), judge, filed date, `opinion_type` (first 400 chars), `irc_section` (§7623 subsections), and a conservative `outcome` classifier (first 8000 chars). Returns a `confidence_score`; sets `is_whistleblower` from the W-suffix or `WHISTLEBLOWER` caption. |
| `annual_reports.py` | Download P5241 by URL **publication** year (2009–2025), detect the covered **fiscal** year from cover-page text (URL year is off-by-one), parse Table 1. Handles three layouts: modern FY2021+ single-year, legacy 3-FY-column (`_parse_table_1_legacy_text`), and Acrobat **PDF portfolios** that bundle multiple FYs as embedded files. Writes `irs_annual_stats` via `INSERT OR REPLACE`. |
| `llm_schema.py` | Pydantic `IrsOpinionLLM` model for LLM-augmented re-extraction of edge cases. Not invoked by `run.py`. |
| `run.py` | Orchestrator: discover (CL + TWLF + annual) → download PDFs → extract+parse (with OCR fallback) → persist to `wb.db` with CL/TWLF merge and §7623-filtering. |

### How `run.py` ties it together

1. **Discover + download** (`discover_and_download_all`): CL discovery, TWLF discovery, annual-report parse; then download CL PDFs to `pipeline.constants.PDF_DIRS["IRS"]` and TWLF PDFs to `01grab/irs/twlf_pdfs/`. P5241 PDFs land in `01grab/irs/annual_reports/`.
2. **Extract + parse** (`extract_and_parse`): PyMuPDF (`fitz`) text extraction; `pipeline.ocr.should_ocr` density check triggers GPU easyOCR on the **first 4 pages only** (`_OCR_PAGE_BUDGET`) for scanned orders with no text layer. Cover-page parse **recovers the docket** when CL returned an empty `docketNumber` and **promotes** the CL `source_id` to the suffixed docket the cover actually prints (CL strips the trailing `W`).
3. **Persist** (`_persist_artifacts` → `_merge_into_opinions`): CL rows insert first; non-§7623 hits (`is_whistleblower=0`, non-TWLF) are **dropped at insert and logged** to a filtered-hits JSONL (never silently). TWLF rows are re-keyed onto the matching CL opinion by `(docket, document_date)` so the attorney holding **merges** onto the existing row (`discovery_source = courtlistener+twlf`) instead of duplicating; only `twlf_holding`/`twlf_citation` are added — CL-derived fields are never overwritten. Then `annual_reports.write_annual_stats` writes the aggregates.

## Run

```bash
uv run python 01grab/irs/run.py            # full discover → download → parse → load
uv run python 01grab/irs/run.py --no-pdfs  # skip PDF download, use cached PDFs only
uv run python 01grab/irs/run.py --dry-run  # run extract/parse but skip all wb.db writes
```

(`01grab` leads with a digit, so `python -m 01grab.irs.run` is rejected by the Python parser — invoke by path. `runner.sh` runs `uv run python 01grab/irs/run.py` as Stage 1–3 for `irs`.) Idempotent: re-runs pick up new CL opinions; same-source re-runs `UPDATE` existing rows.

## Output (wb.db tables)

- **`irs_opinions`** — one row per Tax Court opinion (CL + TWLF unified on docket). Shipped: **46 rows**, all `is_whistleblower=1` (`discovery_source`: courtlistener 16 / twlf 12 / courtlistener+twlf 18).
- **`irs_annual_stats`** — one row per FY per source PDF. Shipped: **10 rows, FY2015–FY2024**, all from IRS Publication 5241 (no GAO rows — GAO-26-107650 is an external cross-check only).

## Key engineering caveats

- **§7623 filtering is the core trap.** The CL query returns any Tax Court opinion that mentions "whistleblower" anywhere; ~half are §7430/§6038/§6330/etc. that merely cite §7623. The cover-page-anchored `is_whistleblower` classifier (W-suffix docket OR `Whistleblower NNNN-NNW` caseName OR cover starting `WHISTLEBLOWER`) decides which CL hits load; filtered hits are written to a filtered-hits JSONL so the raw CL corpus stays fully recoverable. Cases with no recoverable docket are also logged there (`DROPPED_NO_SOURCE_ID`) rather than vanishing.
- **OCR is bounded and logged.** Scanned orders (no text layer) route through the shared `pipeline.ocr` easyOCR singleton, first 4 pages only (every parsed field is cover-page-anchored); OCR is logged, OCR failures mark `ocr_failed` and don't silently drop the row.
- **Annual-report FY ≠ URL year.** P5241 filenames name by *publication* year; FY is read from cover-page text. The modern, legacy-3-FY-column, and PDF-portfolio layouts are **all parsed** — this is why FY2015–FY2019 are present (via `_parse_table_1_legacy_text` / portfolio unwrapping, as the live table confirms). Missing FYs (e.g. FY2008–FY2014) are left absent — no synthetic fill. Implausible §7623(a)/(b) splits from blank source cells are set NULL while keeping the trustworthy totals.
- **DB write contention.** `wb.db` is shared across all five agency ingests (WAL serializes writers). The IRS extract+OCR phase can run ~5 min, so the cheap insert burst retries on `database is locked` (bounded, logged, re-raises on exhaustion) rather than re-paying OCR cost.
- **`outcome` is not analysis-grade as shipped** — see the caveat in `context/schema/irs.md`; use the hand-verified augmentation, not this column. `award_pct_*`/`award_dollar` columns exist but are 0% populated.
