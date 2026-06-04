# CFTC scraper (`01grab/cftc/`)

Ingests **CFTC whistleblower award/denial orders** (from whistleblower.gov) into the comparative DB: `discover → download → extract → parse → load`. Writes `cftc_orders` (one row/PDF) + `cftc_claimants` (one row/claimant) + CFTC `redactions` rows.

This is the **engineering** doc (how the scraper works). For data semantics — what the fields *mean*, the four PDF structural classes, redaction patterns, fill rates, fund mechanics — read **`context/schema/cftc.md`** (source of correctness).

## Source

One canonical source, a hidden Drupal JSON API (no Playwright, no HTML scraping):

```
https://www.whistleblower.gov/json/orders-complete.json?_format=json
```

Returns **all orders in a single response** (~148 entries as of 2026-05). Each entry's `results` field (`Granted` / `Denied` / `Granted; Denied`) is the **canonical outcome ground truth** — the parser never re-derives outcome from PDF text (multi-claimant orders confound text-regex). Each entry's `body` HTML carries the `href` to the order PDF (modern `whistleblower.gov/.../No.%20YY-WB-NN.pdf` or legacy `cftc.gov/...` paths).

## Modules

| Module | What it does |
|---|---|
| `discover.py` | GET the JSON API; for each entry extract the PDF `href` from the `body` HTML, compute `source_id = Path(unquote(url)).stem`, map `results → doc_type`/`outcome`, compute `fiscal_year` (Oct 1 = next FY). Returns a manifest of ~148 dicts. Raises if `source_id`s aren't unique; logs+skips entries with an unknown `results` value or a non-PDF href. |
| `download.py` | Async download each PDF to `01grab/cftc/pdfs/` (filename = `normalize_filename(source_id)`), SHA-256 dedup via `pipeline.pdf_downloader`. Concurrency 5; rate-limited by `pipeline.http_client` (CFTC = 5 req/s). Rewrites the one dev-host entry (`whistleblower-dev.ctacdev.com → www.whistleblower.gov`, same path) so it resolves. |
| `extract.py` | PyMuPDF text extraction. **Doc-level density gate:** if `len(text.strip())/page_count < MIN_CHARS_PER_PAGE` (`pipeline.ocr`), re-OCR every page via easyocr and set `extraction_method='pymupdf+easyocr'`. Counts text-pattern redaction markers (`Redacted`, `***`, `_____`, unicode blocks) → `redactions` rows. |
| `parse.py` | Per-claimant splitter + field extraction. Determination number from filename stem first (Class C boilerplate stems exempted → NULL; legacy `WB-APP-…` text fallback). Three claimant regimes by `source_id`/body: Class C `165.7(e)(2)` aggregate (split on `FINAL ORDER – THIS` markers), modern multi-claimant (caption `("Claimant N")` enumeration), single-claimant fallback. Award %/$, sanctions, `165.9(b/c)` factor citations, `denial_reason`, panel signatories. For `Granted; Denied` (mixed) orders, refines per-claimant outcome from grant/deny verb scoping. |
| `run.py` | Orchestrator: `discover → download → extract → parse → upsert`. Records pipeline-run rows via `pipeline.db`. Prints a JSON result summary (manifest size, processed/failed, diagnostics head). |
| `llm_schema.py` | Pydantic models (`CftcOrderLLM`, `CftcClaimantLLM`) for the optional LLM-augmented extraction layer. **Not** used by `run.py`. |
| `__init__.py` | Package shim; the digit-leading `01grab` package can't be `python -m`'d, so `run.py` bootstraps `sys.path` + binds `__package__` when invoked by path. |

## Run

```bash
uv run python 01grab/cftc/run.py            # full pipeline (discover → download → extract → parse → load)
uv run python 01grab/cftc/run.py --dry-run  # discover + download only; no extract / no DB write
uv run python 01grab/cftc/run.py --force    # ignore the OCR sidecar cache (re-OCR every triggered page)
```

Invoked by `runner.sh` (Stage 1–3) as `uv run python 01grab/cftc/run.py`. `DB_PATH` env var overrides the target DB (default `02build/wb.db`).

## Output

Writes three tables in `02build/wb.db` (schema in `02build/schema.sql`):

- **`cftc_orders`** — one row per PDF, PK `source_id`. `INSERT OR REPLACE` (idempotent on re-run). ~148 rows.
- **`cftc_claimants`** — one row per claimant, FK `order_source_id → cftc_orders.source_id`, UNIQUE `(order_source_id, claimant_label)`. Delete-then-reinsert per order (clean idempotency). ~270 rows (multi-claimant orders fan out; the one Class C `165.7(e)(2)` 2021-05-05 aggregate alone is 23 rows).
- **`redactions`** (cross-agency) — CFTC rows keyed by `agency='CFTC' AND source_id`; cleared + reinserted per order. CFTC is the densest redactor in the corpus.

`run.py` sets `needs_review=1` when: det_num missing on a non-Class-C doc, OCR page failures occurred, or zero claimant rows were produced.

See `context/schema/cftc.md` for per-field semantics, fill rates, and verification.

## Caveats

- **Idempotent.** Re-runs are safe: PDFs dedup by SHA-256, orders upsert by `source_id`, claimants/redactions delete-then-reinsert.
- **OCR.** ~47/148 PDFs are scanned (mostly 2015–2023). OCR output is cached in `01grab/cftc/pdfs/<name>.ocr.txt` keyed by a `<name>.ocr.sha256` sidecar (cache invalidates on PDF content change, not mtime). `--force` ignores the cache. Per-page OCR failures are surfaced (not swallowed) and force `needs_review=1`.
- **Redaction.** CFTC redacts heavily — award %, sanctions, covered-action ref, and award $ are usually `Redacted`. Parser sets `*_redacted=1` flags rather than fabricating values; `award_pct`/`sanctions_collected` are NULL by design on most rows. Statutory-boilerplate `10–30%` ceiling language is explicitly suppressed so it isn't mistaken for a per-claimant award.
- **Outcome is JSON-derived, not PDF-derived.** `outcome`/`doc_type` always come from the JSON `results` field; only `Granted; Denied` mixed orders trigger per-claimant text refinement.
- **Class C has no determination number** (boilerplate-titled `165.7(h)`/`165.7(e)(2)` denials) — `determination_number` is NULL by design (~96.7% fill overall).
- **Rate limits.** No throttle observed in practice; `pipeline.http_client` applies CFTC = 5 req/s + download concurrency 5 for politeness. Standard User-Agent, no auth.
- **No annual-stats table.** There is no `annual_reports.py` in this directory and no `cftc_annual_stats` table. CFTC FY aggregates are derived ad hoc from `cftc_orders` via `GROUP BY fiscal_year`.
