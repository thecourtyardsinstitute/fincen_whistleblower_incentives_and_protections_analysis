# Methodology

How we build pipelines in this repo: function-driven research, hands-on data characterization before any code, manual verification against source, no fallback chains.

This doc captures the *pattern* every per-agency pipeline follows. The per-agency docs (`context/schema/<agency>.md`) show the pattern instantiated.

---

## Function-driven research, not test-driven development

The core posture: every claim about data shape must come from actually opening the source and reading it. Notes, summaries, and intermediate analyses are inputs - the source documents are ground truth.

This means: before any scraper is written, open the source URL in Chrome MCP, characterize the page structure, read sample PDFs by eye, find the heterogeneity classes, and only THEN design the parser. The pipeline reflects the verified data shape.

Concretely: each agency's pipeline build starts with a "hands-on data characterization" pass - opening 12-15 sample PDFs spanning vintages and classes, mapping every variation, before touching the regex.

## The stages

The pipeline build proceeds through six stages. The condensed version:

| Stage | What happens |
|---|---|
| Program & data-source mapping | Verify which programs exist and what they publish - first principles from statute, agency site, and Chrome MCP |
| Per-source canonical verification | Prove the access method works on one document with the production stack (httpx, UA, rate limit) |
| Schema design | Multi-table per-agency schemas fit to the verified data shape (case-level vs. aggregate vs. metadata) |
| Pipeline construction | One canonical idempotent pipeline per source: `discover` -> `download` -> `extract` -> `parse` -> `run` |
| Drive each source to 100% | Full capture or fully-documented impossibility with cited evidence |
| Reproducibility | `runner.sh` reproduces from scratch via `uv sync && bash runner.sh` |

Stages are sequential within a source; parallel across sources once the mapping and canonical-verification stages are done.

## Non-negotiable bars

These are firm:

- **One canonical path per source. No fallback chains.** If OCR is needed, OCR everything that needs it under one canonical heuristic. Don't build EFTS-then-page-scrape-then-Playwright fallbacks. If OCR is the right answer, OCR is the only answer.
- **100% or documented impossibility.** Each pipeline ends at full capture of the canonical source, or at an explicit "cannot be obtained because X" with cited evidence (e.g., CFTC's `WB-APP-2013-01-04-01` whose JSON URL points to a 404'd dev host).
- **Plan -> test on one doc -> benchmark -> build -> drive to 100% -> move on.** No jumping to implementation before Chrome-verifying the source. No long jobs before benchmarking.
- **No ad-hoc fix scripts.** Fix the source file. No `fix_all.py`, `patch_dates.py`, `retry_failed.py`. If a parser is wrong, the parser changes; no patch layer.
- **Standalone per-agency tables.** No universal `documents` envelope. Each agency owns its schema outright: `sec_orders` + `sec_claimants`; `cftc_orders` + `cftc_claimants`; `irs_opinions` + `irs_annual_stats`; `ftc_cases` + `ftc_case_documents` + `ftc_sentinel_annual` + `ftc_sentinel_state_year`; `oalj_decisions` + `osha_complaint_outcomes`. Cross-agency analysis is built in `03analysis/` per-table utils plus a single `v_claimant_outcomes` view that unifies SEC/CFTC/IRS claimant-level rows for the questions where one cross-agency surface is genuinely useful (every other cross-agency question is one-off and runs against the per-agency tables directly). The data shape really is different across agencies; the schema reflects that.
- **Burn it down if needed.** Stale DBs and obsolete code are deleted clean. No backward-compat shims, no version flags, no v1-vs-v2 branching at runtime. The code IS the code.

## Verification cadence

Every pipeline build has four verification checkpoints:

1. **Small-N hand-verified extraction test** (12-15 PDFs hand-chosen to span the heterogeneity classes). Every assertion is a hand-derived ground truth from reading the PDF by eye. The test passes only when every assertion holds.
2. **Small-N corpus-scale fill rate measurement** (50-100 PDF sample). Tells us what % of each field we expect to populate in production. The expected fill rates are documented per-agency, so the drive-to-100% stage can compare actuals against expectations and flag drift.
3. **Annual-stats cross-validation** against GAO-26-107650 (for the agencies it covers) and against the agency's own annual reports. Per-FY scraped counts vs. official counts. Any gap > 5% is investigated, not absorbed.
4. **Manual spot-check of the final DB.** Take a random sample of rows by stratification (vintage, doc_type, FY), open the source PDF, verify the row matches. This catches silent extraction failures that pass per-field unit tests.

The shared `pipeline/` utilities (httpx + tenacity + per-agency semaphore in `http_client.py`, SHA-256 dedup in `pdf_downloader.py`, SQLite helpers in `db.py`) are reusable across agencies. The agency-specific parse logic is the per-agency surface, tested per-agency against hand-verified corpora.

## Tooling

**Chrome MCP before any scraper:** Two-minute Chrome inspection beats hours of debugging wrong assumptions about page structure or API surface. (Example: EDGAR Full-Text Search at `efts.sec.gov` looks like a natural fit for SEC whistleblower discovery but doesn't index administrative releases - a Chrome inspection of the listing page surfaces the actual discovery path immediately.)

**Shared pipeline utilities** at `pipeline/`:
- `user_agent.py` - the single canonical User-Agent string `fincen-whistleblower-analysis [<your-contact-email>]`. Every HTTP client in every agency MUST import this. Per-agency UA copies were a recurring source of inconsistency (one UA whitelisted at the source, three diverged copies leaking through).
- `http_client.py` - async httpx + tenacity + per-agency rate-limit semaphore. Retries on transient network errors only (no retries on 4xx).
- `pdf_downloader.py` - SHA-256-dedup'd PDF cache. Re-exports `sha256_file` from `text_utils` so the dedup hash is computed once, consistently.
- `text_utils.py` - `normalize_filename`, `sha256_file`, `mtime_or_zero`, `normalize_dashes`, `federal_fiscal_year`. Every agency uses these instead of rolling its own filename sanitizer or FY calculation.
- `ocr.py` - `MIN_CHARS_PER_PAGE = 100` (calibrated against a hand-verified sample across all 5 agencies, documented in-module), `OCR_DPI = 200`, `should_ocr(text, page_count)`, `get_easyocr_reader()` singleton, `ocr_pdf_page()`. The single OCR threshold + singleton is shared so we don't reload easyocr's 64MB model per PDF.
- `db.py` - SQLite helpers. `record_pipeline_run` logs git_sha unavailability explicitly (no silent swallow).
- `playwright_utils.py` - only invoked when Chrome MCP verification confirms JS rendering is unavoidable. None of the 5 pipelined sources need this.
- `logging_config.py` - structlog setup.
- `constants.py` - shared constants (`DB_PATH`, `PDF_DIRS`, `RATE_LIMITS`). Re-exports `USER_AGENT` from `user_agent.py` for back-compat.

## Anti-patterns to avoid

- **Trusting a "documented" API without Chrome-verifying.** EDGAR Full-Text Search at `efts.sec.gov` does not index SEC whistleblower orders despite looking like the right surface. The listing page at `sec.gov/enforcement-litigation/whistleblower-program/final-orders-whistleblower-award-determinations` is the only discovery path. Chrome-verify before assuming any documented endpoint indexes the corpus you care about.
- **Building fallback chains for unclear sources.** Playwright-fallback, page-scrape-fallback. One canonical path. If the canonical path is wrong, fix the canonical path.
- **Running long jobs without benchmarking.** A 3-hour CPU OCR batch on 211 docs (some empty) is a wasted day. Benchmark on 10 PDFs first.
- **Forcing one schema when data has two shapes.** Aggregate annual stats and case-level outcomes are different shapes. Don't shoehorn one onto the other.
- **Forcing a theoretical scope onto the pipeline.** Pipeline scope is decided by what's actually publishable and pipelinable, not by what is theoretically interesting.
- **Deferral thinking.** "Defer to later." "Future migration could..." No. If a decision is needed, decide now. If a fix is needed, fix now. Scale-up must be mechanical - already-validated code on more data, no new scope or schema decisions at scale time.
- **"Sketching" instead of building.** A sketched schema isn't a schema. Either write it, test it, hand-verify it on real data, or drop the scope.

## Reproducibility

`runner.sh` is the production entry point. From a clean checkout:

```bash
uv sync
bash runner.sh
```

It runs `02build/init_db.py` to apply `02build/schema.sql`, then per-agency `01grab/<agency>/run.py` orchestrators, then `02build/validate.py` for completeness assertions, then `02build/export.py` for Parquet output.

Validation asserts per-source completion criteria against the cross-validation sources (GAO tables, agency annual reports). When validation fails, it's a real signal - we don't quiet the assertion; we fix the upstream.

## What gets written down

Per-agency context (`context/schema/<agency>.md`): program + statute + sources + access method + data shape + heterogeneity + schema + pipeline architecture + verification + known limitations + legal context, all in one read. This is the single landing point for that agency.

Cross-cutting context (this doc, `context/README.md`): the comparative landscape and the methodology. Anything that isn't per-agency lives at the cross-cutting level.
