# `01grab/sec/` — SEC Office of the Whistleblower scraper (engineering)

Ingests SEC OWB **final award / denial / barring orders** (one PDF per matter) from sec.gov into `wb.db` as `sec_orders` (one row per PDF) + `sec_claimants` (one row per claimant *unit*).

**Data semantics live in `context/schema/sec.md`** (program law, heterogeneity classes, fill rates, schema columns, verification). This doc is the engineering companion: how the scraper actually works.

---

## Source

One canonical discovery surface — the OWB final-orders listing page (server-rendered HTML, one GET, no pagination/JS):

```
https://www.sec.gov/enforcement-litigation/whistleblower-program/final-orders-whistleblower-award-determinations
```

The listing's anchor **label** (`Award Order (PDF)`, `Denial Orders (PDF)`, `Award and Denial Order (PDF)`, `Order Barring Claimant (PDF)`, …) and **date** are the authoritative `doc_type` / `single-vs-aggregate` / `document_date` signals — captured *before* opening any PDF. (EFTS / EDGAR full-text search does **not** index these admin orders; the listing is the only path. See `sec.md`.)

---

## Module pipeline

`discover → download → extract → parse → load`, orchestrated by `run.py`.

| Module | What it does |
|---|---|
| `discover.py` | One `httpx` GET of the listing URL; BeautifulSoup parses each `<tr>` (date cell + one or more `*.pdf` anchors → one `ListingRow` each). Maps the anchor label → `(doc_type, single_or_aggregate)` via `LABEL_MAP` (10 known labels → 6 `doc_type`s); **unknown labels are recorded as a warning, never silently classified**. Derives `order_date` / `fiscal_year` (federal FY) / `source_id` (URL-decoded filename stem). Dedups by URL. |
| `download.py` | Async-downloads each PDF to `01grab/sec/pdfs/` (concurrency 5) via `pipeline.pdf_downloader` (SHA-256 dedup). `canonical_filename()` lowercases + hyphenates; `find_existing()` checks both the raw-URL and canonical on-disk forms (SEC publishes both stylings). Files already on disk are skipped. |
| `extract.py` | PyMuPDF (`fitz`) per-page text. **One allowed fallback**: per-page easyocr OCR when a page has `< MIN_CHARS_PER_PAGE` (100, shared in `pipeline/ocr.py`) **or** matches `_looks_like_broken_cmap()` (shifted-ASCII gibberish). `extraction_method` = `pymupdf` or `pymupdf+easyocr`. Returns full `raw_text` (pages joined by `\f`) + page-1 `cover_page_text`. |
| `parse.py` | Structured-field extractor. `parse_order(raw_text, cover_page_text, doc_type, listing_aggregate)` → `ParsedOrder` + `list[ParsedClaimant]`. Claimant splitter applies strategies in order: joint-detection → `As to Claimant N` headers → outline form → single-claimant fallback. Redaction-tolerant regex (`***`, `---`, `Redacted`, line-wrapped `Reda cted`); award-pct words-or-numerals, **rejected outside the 10–30 statutory range** and excluding joint-split (`50% of their joint award`) language. `map_doc_type_to_documents_doc_type()` maps the SEC granular type to the cross-agency family. |
| `load.py` | Upserts each parsed record into `wb.db`: `INSERT OR REPLACE` on `sec_orders`, `DELETE`+`INSERT` on `sec_claimants` (idempotent — matches the CFTC pattern). Computes `needs_review` from already-surfaced signals (failed OCR page / parse warning / unclassified outcome / no claimants). Hashes the PDF (`pdf_sha256`, cached). |
| `llm_schema.py` | Pydantic models (`SecOrderLLM`, `SecClaimantLLM`) for the LLM-augmented extraction of granular per-claimant factor / denial content the regex parser can't reliably get. Anti-hallucination guardrails: absent-vs-redacted split, joint = ONE unit, pct clamped to [10,30] (out-of-range → `award_pct_redacted=True`, not fatal). Schema definition only — not invoked by `run.py`. |
| `run.py` | Orchestrator (`asyncio`). discover → (optional download) → extract → parse → load, committing every 50 docs + at the end. Emits a per-PDF JSONL audit record (incl. structured error rows for `unknown_listing_label` / `pdf_missing_on_disk` / per-doc exceptions). |

---

## Run

```bash
# Full corpus (default; loads wb.db). NOTE: -m form is broken — the package
# name leads with a digit — so always invoke by path:
uv run python 01grab/sec/run.py

uv run python 01grab/sec/run.py --download     # download missing PDFs first
uv run python 01grab/sec/run.py --limit 10     # dry-run on 10 docs
uv run python 01grab/sec/run.py --no-ocr       # skip the easyocr fallback
uv run python 01grab/sec/run.py --no-load      # emit JSONL only, don't touch wb.db
uv run python 01grab/sec/run.py --out audit.jsonl   # write the audit JSONL to a file
```

Flags: `--limit N`, `--download`, `--no-ocr`, `--out PATH`, `--no-load`, `--force` (accepted; currently a no-op placeholder for per-row cache invalidation — re-runs are already idempotent via the upsert). `runner.sh` invokes `uv run python 01grab/sec/run.py` (no flags) as the SEC ingest stage; the DB load is on by default.

---

## Output (wb.db tables)

- **`sec_orders`** — one row per PDF, PK `source_id`. ~1,011 rows. (Release/file/reference numbers, claimant counts, aggregate award pct/dollar + redaction flags, related-action / covered-action counts, `needs_review`.)
- **`sec_claimants`** — one row per claimant *unit* (a joint co-claimant pair = ONE row). ~1,162 rows. FK `source_id` → `sec_orders`. Carries the denormalized doc metadata (`pdf_url`, `document_date`, `fiscal_year`, `doc_type`, `page_count`, `extraction_method`), per-claimant outcome / award pct / dollar / denial category / `factor_section_text` + seven `factor_*_present` booleans.

`run.py` writes only these two tables. The `redactions` cross-agency table and the `sec_annual_stats` aggregate layer (FY2016–FY2025 program totals) are described in `sec.md` but are **not** produced by this `run.py` — `sec_annual_stats` is built separately from the SEC OWB Annual Reports to Congress.

Row-level fill rates, per-field semantics, and the join (`sec_claimants.source_id = sec_orders.source_id`) → **`context/schema/sec.md`**.

---

## Engineering caveats

- **Rate limits / UA:** SEC requires a User-Agent with a real name + contact email or returns 403, and rate-limits ("Request Rate Threshold Exceeded"). Handled by `pipeline/http_client.py` (`make_client`, semaphore + tenacity backoff) and `pipeline/user_agent.py`. Download concurrency is fixed at 5.
- **Listing label is load-bearing.** `doc_type` / single-vs-aggregate come from the anchor label, not the filename or PDF body. An **unknown label is fatal at serialize time** (`run.py._serialize_order` raises) — fix is to add the label to `discover.LABEL_MAP`, never to guess. Body-text cross-check is defense-in-depth, never a silent override.
- **Redaction is pervasive and by design.** Award % and sanctions totals are usually masked (`***` / `Redacted` / line-wrapped `Reda cted`). Extraction flags `*_redacted=1`; it does **not** invent values. Per `sec.md`, `total_sanctions_collected` is **never populated** and `total_sanctions_redacted` is `0` on all rows — do not treat sanctions as a usable field.
- **OCR:** easyocr fires per-page only on `<100` chars or broken-CMap (~5% of pages); CPU OCR is ~0.1 PDF/s vs ~16 PDF/s for PyMuPDF. If easyocr isn't installed, an OCR-needing page **raises** (not a silent empty-text fallback). `--no-ocr` records a warning + leaves the page's thin text.
- **Idempotency:** re-runs upsert (`INSERT OR REPLACE` orders, `DELETE`+`INSERT` claimants), so the listing drift (~4–9 new orders/month) is picked up safely; commits every 50 docs survive interruption. PDFs on disk but absent from the live listing are superseded versions and are not re-fetched (discover is authoritative for "current").
- **`factor_*_present` = keyword-present, NOT factor-weighed-for-this-claimant** (fires on the rule's verbatim boilerplate menu); granular per-factor content is the LLM-augmented job (`llm_schema.py`). See the caveat in `sec.md`.
