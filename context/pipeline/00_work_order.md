# The Data Foundation — How `wb.db` Is Built, End to End

This is the canonical provenance doc for the **data layer** of the FinCEN whistleblower
comment project. Read it to understand where every row in `02build/wb.db` comes from and
how the pieces fit. It is the **engineering** companion; the **data semantics** (what each
field means, source bias, by-design absences) live in `context/schema/<agency>.md` — this
doc points there rather than duplicating it.

> Scope: this is the data foundation only. The empirical analysis + the FinCEN comment
> drafts are a separate layer (the research **threads** under `context/threads/`, which
> read from `wb.db`). FinCEN itself is the *target* of the comment, not a data source.

---

## 1. Big picture

```
  PRIMARY SOURCES                01grab/  (per-agency scrapers)         02build/
  ───────────────                ───────────────────────────           ────────
  SEC final-orders page  ─┐
  CFTC orders JSON API   ─┤
  IRS CourtListener +    ─┤   discover → download → extract →     ┌─►  wb.db  (SQLite,
     TWLF + Pub 5241      │   parse → load  (writes wb.db)        │    FROZEN/canonical)
  FTC legal-library +    ─┤                                       │
     data.gov CSVs +      │   (each agency = one run.py,          │
     Consumer Sentinel    │    invoked by runner.sh)              │
  DOL OALJ caselist +    ─┘                                       │
     OSHA aggregates                                              │
                                                                  ▼
                            02build/init_db.py  ── schema.sql ──► (creates the tables)
                            02build/validate.py ──────────────► integrity / count report
                            02build/export.py   ──────────────► 99datastore/<run>/  (parquet
                                                                 per table + wb.db copy
                                                                 + manifest.json)
                                                                  │
                                                                  ▼
                            03analysis/  (cross-program scripts)   ───►  research threads
```

Five agencies are scraped from their **canonical primary sources** into one comparative
SQLite DB. The orchestrator is `runner.sh`. The DB is the system of record; everything
downstream (snapshots, analysis, threads) reads from it.

`pipeline/` is the shared library every scraper imports (HTTP, DB, PDF download, OCR,
logging, text utils). `DB_PATH` defaults to `02build/wb.db` and is overridable via the
`DB_PATH` env var (`runner.sh` sets it explicitly).

---

## 2. Stages (what `runner.sh` runs)

`runner.sh` does `uv sync` then runs these in order. `set -euo pipefail`, so a failing
stage aborts the run — **except** the Stage 6 analysis scripts, which are guarded with
`|| echo` and are allowed to fail without killing the pipeline.

| Stage | Command | What it does | Output |
|---|---|---|---|
| **0 · Init DB** | `uv run python 02build/init_db.py` | Runs `02build/schema.sql` via `executescript` (idempotent `CREATE TABLE IF NOT EXISTS`); sets WAL + foreign-keys pragmas. | Creates/updates all tables in `wb.db`. |
| **1–3 · Ingest** | `for agency in sec cftc irs ftc dol: uv run python 01grab/<agency>/run.py` | Per-agency discover → download → extract → parse → load. Each `run.py` writes its own tables (see §3). Idempotent (PDF SHA-256 dedup; rows upserted by source key). | Per-agency tables in `wb.db`. |
| **4 · Validate** | `uv run python 02build/validate.py` | Cross-references scraped per-FY counts. **Only IRS has an official-source comparison** (`irs_annual_stats.total_awards_paid_count`); SEC/CFTC print `N/A` because their listing/JSON *is* the canonical count. Prints a per-agency totals block; flags any IRS FY with >5% Tax-Court-vs-total delta. | stdout report (not a row write). |
| **5 · Export** | `uv run python 02build/export.py` | Reads 15 named tables via Polars `read_database_uri`, writes one parquet each into a timestamped+git-SHA run dir, copies the live `wb.db` in, and **appends** an entry to `99datastore/manifest.json`. Each export step is narrowly try-wrapped so a failure records `error_step` instead of silently dropping a table. | `99datastore/<ts>_<sha>/*.parquet` + `wb.db` copy + manifest entry. |
| **6 · Analysis** | `uv run python 03analysis/src/redaction_analysis.py` then `…/program_comparison.py` | Cross-program analysis. Both are `|| echo`-guarded — a failure prints a note and the pipeline still reports complete. | analysis artifacts (see `03analysis/`). |

**Note on the `01grab` package name:** the directory leads with a digit, so
`python -m 01grab.<agency>.run` is rejected by the Python parser. Every `run.py` therefore
uses a script-form bootstrap (puts repo root on `sys.path` and binds `__package__`) and is
invoked **by path** (`python 01grab/<agency>/run.py`), which is exactly what `runner.sh` does.

---

## 3. Per-agency ingest

Each agency is one `run.py` orchestrating its own modules. The **engineering** detail
(module-by-module, source URLs, OCR/throttle handling, idempotency) is in each
`01grab/<agency>/README.md`; the **data semantics** are in `context/schema/<agency>.md`.

| Agency | Primary source | Key `wb.db` tables | Engineering README |
|---|---|---|---|
| **SEC** | OWB final-orders listing page (server-rendered HTML) → order PDFs; OWB Annual Reports → `sec_annual_stats` | `sec_orders` (1/PDF), `sec_claimants` (1/claimant unit), `sec_annual_stats` | `01grab/sec/README.md` |
| **CFTC** | `whistleblower.gov/json/orders-complete.json` (canonical) → order PDFs | `cftc_orders` (1/PDF), `cftc_claimants` (N/order) | `01grab/cftc/README.md` |
| **IRS** | CourtListener (Tax Court §7623 opinions) + TWLF (attorney-curated) + IRS Publication 5241 annual reports | `irs_opinions` (1/opinion, CL+TWLF merged on docket+date), `irs_annual_stats` | `01grab/irs/README.md` |
| **FTC** *(no-program control)* | `/legal-library` case-detail HTML crawl + 3 data.gov enforcement CSVs (merged) + Consumer Sentinel reports/CSVs | `ftc_cases`, `ftc_case_documents`, `ftc_sentinel_annual`, `ftc_sentinel_state_year` | `01grab/ftc/README.md` |
| **DOL** *(anti-retaliation only)* | OALJ caselist crawl → ALJ/ARB decision PDFs (7 statutes: AMLA/SOX/CFPA/TFA/STAA/FRSA/ERA) + OSHA aggregate stats from `whistleblowers.gov` | `oalj_decisions`, `osha_complaint_outcomes` | `01grab/dol/README.md` |

Module layout per agency (current clean set):

- **sec** — `discover, download, extract, parse, load, llm_schema, run` (+ `pdfs/`)
- **cftc** — `discover, download, extract, parse, llm_schema, run` (+ `pdfs/`)
- **irs** — `annual_reports, courtlistener, tax_court_parse, twlf, llm_schema, run` (+ `annual_reports/` Pub-5241 PDFs, `twlf_pdfs/`, `pdfs/`)
- **ftc** — `case_detail, data_gov_csvs, dedupe, legal_library, sentinel, llm_schema, run` (+ `pdfs/`)
- **dol** — `aggregate_stats, oalj_discover, oalj_download, oalj_extract, oalj_parse, llm_schema, run` (+ `pdfs/`, `manifests/`, `outputs/`)

Cross-agency tables also live in the schema: `redactions` (per-marker observations, currently
populated by CFTC), `pipeline_runs` (run/stage tracking for observability + idempotency), and
the `v_claimant_outcomes` view (SEC + CFTC + IRS normalised to one per-litigant stream).

### Two `runner.sh`-relevant caveats

1. **DOL gates its `wb.db` write behind `--write-db`** (its OALJ corpus is large + opt-in).
   `01grab/dol/run.py` persists `oalj_decisions` + `osha_complaint_outcomes` only when `--write-db`
   is passed; bare it emits the on-disk manifest + JSONL only. **`runner.sh` passes `--write-db` for
   the `dol` stage**, so the default build loads the DOL tables like the other agencies. Note DOL
   defaults to `--tribunal ALJ`; the ARB appeal layer requires `--tribunal ARB`.
2. **`redactions` is CFTC-only today.** The schema's `redactions.agency` CHECK allows all five,
   but only the CFTC ingest currently inserts rows.

---

## 4. The shared `pipeline/` package

Every scraper imports these; they are the single source of truth for cross-cutting concerns
(one UA, one OCR decision, one DB connection convention).

| Module | Provides |
|---|---|
| `constants.py` | `REPO_ROOT`, `DB_PATH` (env-overridable), `AGENCIES`, `PDF_DIRS` (one PDF dir per agency under `01grab/<agency>/pdfs`), `RATE_LIMITS` (req/s per agency: SEC 10, CFTC 5, IRS 2, FTC 1, DOL 2.5), re-exports `USER_AGENT`. |
| `db.py` | `get_connection` (WAL + `foreign_keys=ON` + `busy_timeout=30000`, `Row` factory), upsert helpers, `record_pipeline_run` / `finish_pipeline_run` (writes `pipeline_runs`). |
| `http_client.py` | Async `httpx` client with per-agency rate limiting (semaphore + interval) and `tenacity` retry on connect/read/timeout. `fetch` / `fetch_bytes` / `make_client`. |
| `pdf_downloader.py` | `download_pdf` with SHA-256 dedup (skips already-downloaded identical bytes); `sha256_file` / `compute_sha256`. |
| `ocr.py` | Shared OCR fallback: `should_ocr` (per-page density check, <100 chars/page ⇒ scanned/broken-CMap) and a single `easyocr` reader singleton. Every agency that OCRs uses these — no per-agency OCR forks. |
| `text_utils.py` | `normalize_filename`, `sha256_file`, `mtime_or_zero`, `normalize_dashes`, `federal_fiscal_year` (FY = Oct 1–Sep 30). |
| `playwright_utils.py` | Headless Chromium context manager — only for sources that genuinely need JS rendering (verified via Chrome before use). |
| `logging_config.py` | `structlog` setup (`setup_logging`, `get_logger`) for structured, greppable run logs. |
| `user_agent.py` | The one canonical `USER_AGENT` string (`fincen-whistleblower-analysis [<your-contact-email>]`) — one whitelisted fingerprint across all federal-source requests. |

---

## 5. How to run it

Prereqs: `uv` (dependency management). All commands run from the repo root.

**Full pipeline (init → ingest → validate → export → analysis):**

```bash
bash runner.sh
```

`runner.sh` exports `DB_PATH=02build/wb.db`, runs `uv sync`, then Stages 0–6. To rebuild
into a scratch DB instead of the frozen canonical one, set `DB_PATH` first
(`DB_PATH=/tmp/scratch.db bash runner.sh`).

**One agency** (each `run.py` has its own flags — see the agency README / `--help`):

```bash
uv run python 01grab/sec/run.py            # discover→…→load full SEC corpus
uv run python 01grab/sec/run.py --limit 10 # small-N dry run
uv run python 01grab/cftc/run.py           # full CFTC; --dry-run = discover+download only
uv run python 01grab/irs/run.py            # CL + TWLF + Pub 5241; --dry-run / --no-pdfs
uv run python 01grab/ftc/run.py            # full crawl; --max-pages N for a dry run
uv run python 01grab/dol/run.py --write-db # --write-db persists DOL to wb.db (runner.sh passes it; see §3)
```

**Individual maintenance scripts** (after a build):

```bash
uv run python 02build/init_db.py    # (re)create schema in wb.db
uv run python 02build/validate.py   # count report (IRS official cross-check)
uv run python 02build/export.py     # snapshot to 99datastore/
```

Idempotency: re-running any agency is safe. PDFs dedup by SHA-256; case rows upsert by
source key (`source_id` / `source_url` / `pdf_url` depending on agency). An interrupted
crawl resumes from the DB (FTC reads its already-ingested `source_url`s; SEC/CFTC commit
in batches).

---

## 6. Where the data + schema live, and how correct it is

- **`02build/wb.db`** — the frozen, canonical comparative DB. **Do not extend its schema.**
  All new analysis/derived fields live inside a thread's `data/` (per the frozen-DB
  rule), never in this schema. The schema definition is `02build/schema.sql`.
- **`context/schema/<agency>.md`** — per-agency **data semantics**: field meanings, source
  bias, completeness, and by-design absences (e.g. award $ redacted under IRC §6103; tip
  volumes only in annual reports). Plus `context/schema/00_methodology.md`. Read these before
  querying any derived field.
- **`99datastore/<ts>_<sha>/`** — versioned export snapshots: one parquet per table + a copy
  of `wb.db`, indexed by `99datastore/manifest.json`. Keep only the latest run.

**Correctness status (as of 2026-05-29):** the DB is trustworthy as a *descriptive corpus of
cases/claimants with primary-source PDFs attached*. The case corpora are ~100% complete against
their published universes (e.g. SEC ~1,011 orders vs 1,012 live PDFs; CFTC 148 orders / 507
claimants byte-perfect; CFTC `mixed` resolved 93→13). Known **semantic** defects and the
program-scale/magnitude gaps (which structurally live in agency annual reports, not case PDFs —
hence the `sec_annual_stats` / `irs_annual_stats` aggregate layer) are documented per agency in
`context/schema/<agency>.md` (field meanings, source bias, completeness, by-design absences).

Treat those per-agency schema docs as the live caveat list for any cross-program analysis; this
pipeline doc tells you *how the foundation is built*, those tell you *where to trust it*.
```