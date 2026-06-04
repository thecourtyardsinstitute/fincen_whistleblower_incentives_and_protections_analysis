# `01grab/` — the scrape layer

`01grab/` holds the **per-agency scrapers** that populate the canonical comparative DB (`02build/wb.db`) from **primary sources** — agency listing pages, JSON/CSV APIs, court records, and PDF orders/opinions. Each agency is a self-contained Python package (`01grab/<agency>/`) with one orchestrator, `run.py`. The pipeline orchestrator `runner.sh` runs all five as **Stage 1–3** (per agency: `uv run python 01grab/<agency>/run.py`), after `02build/init_db.py` (Stage 0) creates the schema and before `02build/validate.py`/`export.py` (Stage 4–5).

This is the **engineering** layer. The **data semantics** for each agency — program law, biases, column meanings, fill rates, known caveats — live in `context/schema/<agency>.md`; the per-agency `README.md` here documents only *how the scraper works* and points to the schema doc for meaning. Read the schema doc when you need to know what a field *means*; read here when you need to know how it was *grabbed*.

## The run-path convention

Most agencies follow a **discover → download → extract → parse → load** pipeline, with agency-specific variation:

- **discover** — enumerate the source (HTML listing walk, JSON/CSV API, court-record search) into a manifest of documents/records.
- **download** — fetch PDFs to the agency's `pdfs/` dir; deduped by SHA-256, idempotent on re-run.
- **extract** — pull text out of each PDF (PyMuPDF/`fitz`); OCR fallback (shared `pipeline.ocr` GPU easyOCR) only when a PDF has no text layer, gated by a density check — never silent.
- **parse** — structured field extraction (cover-page-anchored regex / parsers) into per-document records.
- **load** — upsert into the agency's `wb.db` tables (idempotent: keyed on `source_id`/`source_url`).

Agencies diverge from this skeleton where the source demands it: IRS merges three discovery streams (CourtListener + TWLF + Pub 5241) and re-keys/de-dupes across them; CFTC discovers from a single JSON API rather than an HTML walk; FTC merges an HTML crawl with three data.gov CSVs and writes incrementally (DB-resumable); DOL adds a BS4 aggregate-stats stage and gates its DB write behind a flag. See each `README.md` for the exact module wiring.

### Why `uv run python 01grab/<agency>/run.py` (not `-m`)

The package directory `01grab` **leads with a digit**, so `python -m 01grab.sec.run` is rejected by the Python parser (digit-leading identifier). Every `run.py` is therefore invoked **by file path**, and each contains a script-form bootstrap that puts the repo root on `sys.path` and binds the module into its real package (`01grab.<agency>`) so the relative imports resolve unchanged. `runner.sh` invokes them this way.

## Agencies

Each `run.py` writes the **case/document-level** tables listed below. (Other `wb.db` tables — `sec_annual_stats`, `ftc_sentinel_annual`/`ftc_sentinel_state_year`, `pipeline_runs` — are **not** written by the standard `run.py` path; see Caveats.)

| Agency | Primary source(s) | `wb.db` tables (via `run.py`) | README |
|---|---|---|---|
| **SEC** | OWB final-orders listing page, sec.gov (server-rendered HTML, one GET) | `sec_orders`, `sec_claimants` | [`sec/README.md`](sec/README.md) |
| **CFTC** | whistleblower.gov `orders-complete.json` API + order PDFs | `cftc_orders`, `cftc_claimants`, `redactions` (CFTC) | [`cftc/README.md`](cftc/README.md) |
| **IRS** | CourtListener API (Tax Court §7623 opinions) + TWLF curated cases + IRS Pub 5241 annual reports | `irs_opinions`, `irs_annual_stats` | [`irs/README.md`](irs/README.md) |
| **FTC** | ftc.gov legal-library case-detail crawl + 3 data.gov enforcement CSVs | `ftc_cases`, `ftc_case_documents` | [`ftc/README.md`](ftc/README.md) |
| **DOL** | dol.gov OALJ caselist + decision PDFs + whistleblowers.gov OSHA aggregates | `oalj_decisions`, `osha_complaint_outcomes` | [`dol/README.md`](dol/README.md) |

Per-agency `llm_schema.py` modules hold Pydantic models for LLM-augmented re-extraction of edge cases; they are **not** invoked by `run.py`.

## Where raw corpora live

The downloaded **primary-source corpora are shipped in-tree** under each agency:

- `01grab/sec/pdfs/`, `01grab/cftc/pdfs/`, `01grab/dol/pdfs/<statute>/` — order/decision PDFs.
- `01grab/irs/pdfs/` (CourtListener), `01grab/irs/twlf_pdfs/` (TWLF), `01grab/irs/annual_reports/` (Pub 5241).
- FTC keeps **no `pdfs/` dir** — it ingests case *metadata* + document *links* (`ftc_case_documents.pdf_url`), not the PDFs themselves.

PDF directories are resolved from `pipeline.constants.PDF_DIRS`. Re-running a `run.py` skips already-downloaded PDFs (SHA-256 dedup), so the shipped corpus is the cache.

## What does NOT live here

This is a scrape layer, not an artifact store. Run logs, manifests, and per-run outputs are **not** the kept product:

- The kept, versioned product is the snapshot in **`99datastore/`** (parquet per table + a `wb.db` copy + `manifest.json`), produced by Stage 5 `02build/export.py`. Build artifacts are transient; the snapshot store is canonical.
- A few agencies emit on-disk working artifacts (e.g. DOL writes `01grab/dol/outputs/oalj_decisions.jsonl` and a manifest, IRS appends dropped-row provenance to `99datastore/irs_filtered_cl_hits.jsonl`) — these are audit/recovery aids, not the DB.
- `02build/wb.db` is **FROZEN/canonical** after the build. New analysis/derived fields live inside research threads' `data/` (`context/threads/<thread>/`), never in the main schema.

## Caveats

- **DOL gates its `wb.db` write behind `--write-db`** (its OALJ corpus is large + opt-in). `runner.sh` passes `--write-db` for the `dol` stage, so the canonical build loads `oalj_decisions` + `osha_complaint_outcomes` like the other four agencies. A bare `uv run python 01grab/dol/run.py` (no flag) produces only the on-disk JSONL/manifest — handy for a dry re-extract. DOL also defaults to `--tribunal ALJ`; ARB appeal rows require `--tribunal ARB`.
- **`sec_annual_stats`, `ftc_sentinel_annual`, `ftc_sentinel_state_year` are aggregate layers built out-of-band, not by `run.py`.** FTC `run.py` writes only `ftc_cases`/`ftc_case_documents` (it does not import `ftc/sentinel.py`, the Consumer Sentinel aggregate scraper); `sec_annual_stats` is built separately from the SEC OWB Annual Reports to Congress. `02build/export.py` snapshots all of them. If you need to rebuild those tables, run their producers separately.
