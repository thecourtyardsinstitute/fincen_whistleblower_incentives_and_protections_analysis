# `01grab/ftc/` — FTC scraper (engineering doc)

Scrapes the FTC **enforcement-case backbone** (HTML legal-library + data.gov CSVs) and, separately, the **Consumer Sentinel Network** annual aggregates, and writes them into the canonical `02build/wb.db`. FTC has **no whistleblower bounty program** — it's the no-program control arm of the comparative DB.

> This is the *engineering* companion. For data semantics, biases, and what the
> fields mean for the comment, read **`context/schema/ftc.md`** — the source of
> correctness. This README documents only how the scraper works.

---

## Sources

| Source | URL | What it feeds |
|---|---|---|
| Legal Library — Cases & Proceedings (HTML) | `https://www.ftc.gov/legal-library/browse/cases-proceedings` | modern enforcement cases → `ftc_cases` + `ftc_case_documents` |
| data.gov enforcement CSVs (3 files) | `ftc.gov/system/files/attachments/data-sets/ftc_{merger,nonmerger,civil_penalty}_*_2.csv` | FY1996–FY2021 historical backfill → `ftc_cases` |
| Consumer Sentinel Network Data Books (CSV-ZIP per CY) | `ftc.gov/system/files/...` (irregular per-year URLs, hardcoded in `sentinel.py`) | consumer-fraud / ID-theft aggregates → `ftc_sentinel_annual` + `ftc_sentinel_state_year` |

---

## Module pipeline

| Module | What it does |
|---|---|
| `legal_library.py` | Async listing crawl of `/cases-proceedings`. Uses `items_per_page=100` (≈61 pages, not the ~305 of the default view). One-segment regex (`_CASE_HREF_RE`) + `HUB_SLUGS` REJECT_SET filter out non-case slugs. Walk self-terminates after `EMPTY_STOP_STREAK=3` consecutive *genuine*-empty pages (detected via Drupal's `view-empty` marker), distinguishing a real corpus tail from a transient stripped 200-OK shell. Exposes `iter_listings()` (used by `run.py`), `parse_listing()`, `discover_pagination_max()`. |
| `case_detail.py` | Pure `parse_case_detail(html, source_url) -> CaseDetail`. No I/O. Requires `<article class="node--type-case node--view-mode-full">` (defense-in-depth alongside the URL filter; rejects hub/listing snippets). Extracts the 9 Drupal `field--name-field-*` selectors, classifies `bureau`/`case_type` from tags, and uses `<meta property="article:published_time">` as the `filing_date` proxy (see caveat). |
| `data_gov_csvs.py` | `fetch_all_csvs()` downloads + normalizes the 3 enforcement CSVs. Strips `#...#` octothorpe wrap on `Matterhyperlink`, normalizes matter numbers (whitespace+dash), derives civil-penalty bureau per-row from enforcement type. Mints a stable synthetic `ftc-csv://` source_url for link-less rows and disambiguates real URLs shared by multiple distinct events (`#evt=<hash>`) — never a silent drop/collapse. |
| `dedupe.py` | `merge_all(html_rows, csv_rows)`. Merges HTML↔CSV **only on the unambiguous 1:1 case** (exactly one HTML row + one unclaimed CSV row for a matter). Matter numbers are *not* unique (one matter can carry many distinct actions), so ambiguous matters stay un-collapsed — conservative, never lossy. Conflict policy: HTML wins title/status/tags/court/docs; CSV wins industry + `filing_date`. |
| `sentinel.py` | Standalone CLI (NOT called by `run.py`). Discovers each CY's PDF landing page for citation, downloads the CSV-ZIP from the hardcoded URL table, and parses headline counts + per-state + JSON-blob secondary dimensions (age/payment/contact/metro/military). Pure parsers; async only for HTTP. CY2017–2024 use the CSV-ZIP path; CY2010–2016 XLS/XLSX are listed but parsing is **not implemented** (logged as `{xls,xlsx}_parsing_not_implemented`). |
| `run.py` | Orchestrator for the **enforcement-case backbone only**: HTML crawl → CSV ingest → merge → upsert into `ftc_cases` + `ftc_case_documents`. Incremental + DB-resumable. |
| `llm_schema.py` | Pydantic schemas (`FtcCaseLLM`, `FtcCaseDocLLM`) for future LLM-augmented PDF mining (penalty/statute/disgorgement). Not wired into the crawl. |

---

## Run

Orchestrated (Stage 1–3 of `runner.sh`) — case backbone only:

```bash
uv run python 01grab/ftc/run.py                 # full crawl + CSV merge → wb.db
uv run python 01grab/ftc/run.py --max-pages 3   # small-N dry run (caps listing pages)
uv run python 01grab/ftc/run.py --db /tmp/x.db  # target a non-canonical DB
```

`run.py` has exactly two flags: `--db` (default `02build/wb.db`) and `--max-pages` (default `None` = auto-discover via the empty-streak stop). Prints a JSON summary (totals, source split, FY range) on completion.

**Sentinel runs separately** (NOT invoked by `run.py` or `runner.sh`):

```bash
uv run python 01grab/ftc/sentinel.py --years 2018 2019 2020 2021 2022 2023 2024
uv run python 01grab/ftc/sentinel.py            # default small-N: 2022 2023 2024
```

It's kept out of the orchestrated run so its per-year landing-page scan doesn't block the enforcement-case crawl; run it on demand when refreshing Sentinel.

---

## Output (wb.db tables)

| Table | Written by | Approx rows (live DB 2026-05-29) |
|---|---|---|
| `ftc_cases` | `run.py` | **2,672** (1,816 html-only + 639 csv-only + 217 html+csv merged) |
| `ftc_case_documents` | `run.py` | 4,635 |
| `ftc_sentinel_annual` | `sentinel.py` | 7 (CY2018–CY2024, CSV-ZIP path) |
| `ftc_sentinel_state_year` | `sentinel.py` | 364 (7 CY × 52 jurisdictions) |

Full column definitions, fill rates, and source enums: **`context/schema/ftc.md`**.

---

## Key engineering caveats

- **Two independent entry points.** `runner.sh` runs only `run.py` (cases + CSVs). The two `ftc_sentinel_*` tables are populated only by a manual `sentinel.py` invocation — a fresh full pipeline run leaves them untouched/stale unless you run `sentinel.py` yourself.
- **`run.py` is incremental + resumable.** Each parsed case is upserted via `ON CONFLICT(source_url) DO UPDATE` (NOT `INSERT OR REPLACE`, which would orphan `ftc_case_documents` FK children) and committed immediately. A kill mid-crawl loses nothing; a re-run reads already-ingested `source_url`/`slug` from `ftc_cases` and skips them. Documents upsert on `(case_id, pdf_url)`.
- **Rate limit.** `RATE_LIMITS["FTC"] = 0.25` (1 request / 4 s) in the shared `pipeline.http_client`. FTC throttles by *cumulative* volume and intermittently serves a 200-OK "stripped shell" (page chrome, result articles removed). Both listing and detail fetches use short, capped (≤20–30 s) status-aware retries through 503/502/504/429/403; a genuine 404 returns immediately. Detail URLs that exhaust retries go to a gentler second-pass re-queue; only a URL failing both passes is logged as `ftc_detail_hard_drop`. Stripped/failed listing pages are surfaced in `ftc_listing_pages_incomplete`, not treated as the corpus end.
- **`filing_date` for HTML rows is a PUBLISH-time proxy, not a true filing date.** It comes from `article:published_time`; ~41% of HTML rows are ≥2 yrs off the real matter-opening year (CMS republish timestamps). Prefer the CSV `MatterEnforcementDate` where a same-matter CSV row exists. Do **not** read the HTML `fiscal_year` distribution as an enforcement-volume time series. (See `context/schema/ftc.md`.)
- **No PDF download / OCR in this layer.** `ftc_case_documents` stores PDF URLs + sizes only; `pdf_path`/`pdf_sha256` are unfilled. Penalty/statute/disgorgement fields are not on the backbone — they require downstream LLM-augmented PDF mining, not yet wired in.
- **No redaction handling needed.** FTC sources are fully public; the only "missing link" case is link-less CSV rows, handled by the synthetic `ftc-csv://` key.
- **Sentinel `total_reports` is the component sum, NOT the FTC published topline** — flagged in `extraction_notes_json` (`total_reports_is_component_sum_...`). The de-duplicated published topline runs ~0.1–0.5% below the sum; read it from the PDF for citation.
- **HISA adjudications** (~25–31 HTML rows, `bureau='Unknown'`) and the legacy XLS/XLSX Sentinel years (CY2010–2016, parsing not implemented) are known exclusions — see `context/schema/ftc.md`.
- **The cleaned module set is the 7 `.py` files here.** Older docs may reference `crawl_batched.py` / `recover_failed.py` / `recover_listing_pages.py` / `test_sentinel.py` — those were removed; their resilience/resume logic now lives inside `run.py` + `legal_library.py`.
